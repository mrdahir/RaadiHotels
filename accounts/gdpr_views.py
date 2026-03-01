"""
GDPR: right-to-be-forgotten and data retention.
"""
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import redirect
from django.conf import settings


@login_required
@require_POST
def request_delete_account(request):
    """
    Right-to-be-forgotten: anonymize or delete user data per retention policy.
    In production, you might queue a job and require email confirmation.
    """
    user = request.user
    # Anonymize PII; keep immutable financial/audit records as required
    user.email = f"deleted_{user.id}@forgotten.local"
    user.username = f"deleted_{user.id}"
    user.first_name = ""
    user.last_name = ""
    user.phone = ""
    user.avatar = None
    user.save(update_fields=["email", "username", "first_name", "last_name", "phone", "avatar"])
    from django.contrib.auth import logout
    logout(request)
    return redirect("home")
