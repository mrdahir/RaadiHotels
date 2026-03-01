from django.urls import path
from . import views_host

urlpatterns = [
    path("properties/", views_host.host_property_list, name="host_property_list"),
    path("properties/create/", views_host.host_property_create, name="host_property_create"),
    path("properties/<uuid:pk>/edit/", views_host.host_property_edit, name="host_property_edit"),
    path("properties/<uuid:pk>/toggle/", views_host.host_property_toggle, name="host_property_toggle"),
    path("properties/<uuid:pk>/availability/", views_host.host_availability, name="host_availability"),
    path("properties/<uuid:pk>/availability/<uuid:avail_pk>/delete/", views_host.host_availability_delete, name="host_availability_delete"),
    path("properties/<uuid:pk>/images/", views_host.host_images, name="host_images"),
    path("properties/<uuid:pk>/images/<uuid:image_pk>/delete/", views_host.host_image_delete, name="host_image_delete"),
    path("properties/<uuid:pk>/images/<uuid:image_pk>/primary/", views_host.host_image_set_primary, name="host_image_set_primary"),
]
