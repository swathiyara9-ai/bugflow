"""Register the custom User model in Django admin."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin view for the custom User model."""

    # Columns shown in the user list
    list_display = ("user_id", "display_name", "email", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("user_id", "display_name", "email")
    ordering = ("user_id",)

    # Override fieldsets because the default expects 'username' which we don't have
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("user_id", "display_name", "role")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )

    # Fields shown when creating a new user via admin
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "display_name", "role", "password1", "password2"),
        }),
    )
