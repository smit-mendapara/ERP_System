import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model for the School ERP using UUID as the primary key.
    Extends AbstractUser to preserve standard username-based authentication,
    password hashing, permissions, and Django admin compatibility.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Unique identifier for the user account.'
    )

    class Meta:
        verbose_name = 'user'
        verbose_name_plural = 'users'
        ordering = ['-date_joined']

    def __str__(self):
        return self.username


class SchoolAdmin(User):
    """
    Proxy model representing School Admin accounts.
    Used in Django Admin to provide a dedicated, simplified management
    workflow exclusively for School Admins.
    """
    class Meta:
        proxy = True
        verbose_name = 'School Admin'
        verbose_name_plural = 'School Admins'
