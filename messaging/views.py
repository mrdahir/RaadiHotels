from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages as django_messages
from django.core.paginator import Paginator
from django.db.models import Q, Max, Count
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Thread, Message
from properties.models import Property


@login_required
def inbox(request):
    """List all conversation threads for the current user."""
    threads = (
        Thread.objects.filter(Q(guest=request.user) | Q(host=request.user))
        .select_related("property", "guest", "host")
        .annotate(
            last_message_at=Max("messages__created_at"),
            unread_count=Count(
                "messages",
                filter=Q(messages__read_at__isnull=True)
                & ~Q(messages__sender=request.user),
            ),
        )
        .order_by("-last_message_at")
    )
    paginator = Paginator(threads, 20)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    return render(
        request,
        "messaging/inbox.html",
        {"threads": page_obj.object_list, "page_obj": page_obj},
    )


@login_required
def thread_detail(request, pk):
    """
    View a conversation thread and its messages.
    Supports HTMX polling via hx-trigger="every 5s" on the message list.
    """
    thread = get_object_or_404(
        Thread.objects.select_related("property", "guest", "host"),
        pk=pk,
    )
    if request.user.id not in (thread.guest_id, thread.host_id):
        return redirect("inbox")

    msgs = thread.messages.select_related("sender").order_by("created_at")

    thread.messages.filter(read_at__isnull=True).exclude(
        sender=request.user
    ).update(read_at=timezone.now())

    context = {"thread": thread, "messages_list": msgs}
    if getattr(request, "htmx", False):
        return render(request, "messaging/partials/messages.html", context)
    return render(request, "messaging/thread.html", context)


@login_required
@require_POST
def send_message(request, pk):
    """Post a new message to an existing thread."""
    thread = get_object_or_404(Thread, pk=pk)
    if request.user.id not in (thread.guest_id, thread.host_id):
        return redirect("inbox")

    body = request.POST.get("body", "").strip()
    if not body:
        django_messages.error(request, "Message cannot be empty.")
        return redirect("thread_detail", pk=pk)

    Message.objects.create(thread=thread, sender=request.user, body=body)
    thread.save(update_fields=["updated_at"])

    if getattr(request, "htmx", False):
        msgs = thread.messages.select_related("sender").order_by("created_at")
        return render(
            request,
            "messaging/partials/messages.html",
            {"thread": thread, "messages_list": msgs},
        )
    return redirect("thread_detail", pk=pk)


@login_required
@require_POST
def thread_create(request):
    """Start a new conversation thread about a property."""
    property_id = request.POST.get("property_id")
    prop = get_object_or_404(Property, pk=property_id, is_active=True)

    if request.user.id == prop.host_id:
        django_messages.error(request, "You cannot message yourself.")
        return redirect("property_detail", slug=prop.slug)

    thread, created = Thread.objects.get_or_create(
        property=prop,
        guest=request.user,
        host=prop.host,
        defaults={"subject": f"Inquiry about {prop.title}"},
    )

    body = request.POST.get("body", "").strip()
    if body:
        Message.objects.create(thread=thread, sender=request.user, body=body)

    return redirect("thread_detail", pk=thread.pk)
