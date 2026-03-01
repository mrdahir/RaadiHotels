"""
Custom user and role-based access (host / traveler / admin).
"""
import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Extended user with UUID PK and role."""

    class Role(models.TextChoices):
        TRAVELER = "traveler", "Traveler"
        HOST = "host", "Host"
        ADMIN = "admin", "Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.TRAVELER)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email or self.username

    @property
    def is_host(self):
        return self.role in (self.Role.HOST, self.Role.ADMIN)

    @property
    def is_traveler(self):
        return self.role == self.Role.TRAVELER or self.role == self.Role.HOST
