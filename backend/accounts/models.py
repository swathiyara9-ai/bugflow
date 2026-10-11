"""
Custom User model for BugFlow.

Uses AbstractBaseUser + PermissionsMixin so we can:
- Use a text primary key (user_id like USR-001) instead of an auto-integer
- Login by email instead of username
- Store a role field (ADMIN / PROJECT_MANAGER / DEVELOPER / TESTER)

AUTH_USER_MODEL = "accounts.User" is set in settings.py BEFORE the first
migration, as required by rules.md §4.
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    """
    Manager for the custom User model.

    create_user / create_superuser follow Django's contract so that
    manage.py createsuperuser and Django internals work correctly.
    """

    def _next_user_id(self):
        """Generate the next USR-XXX id based on the highest existing one."""
        last = (
            self.model.objects
            .order_by("-user_id")
            .values_list("user_id", flat=True)
            .first()
        )
        if last and last.startswith("USR-"):
            try:
                num = int(last.split("-")[1]) + 1
            except (IndexError, ValueError):
                num = 1
        else:
            num = 1
        return f"USR-{num:03d}"

    def create_user(self, email, password=None, user_id=None, **extra_fields):
        """Create and return a regular user with a hashed password."""
        if not email:
            raise ValueError("Email is required.")
        email = self.normalize_email(email)
        if not user_id:
            user_id = self._next_user_id()
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        user = self.model(user_id=user_id, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, user_id=None, **extra_fields):
        """Create and return a superuser (ADMIN role, is_staff=True, is_superuser=True)."""
        extra_fields.setdefault("role", "ADMIN")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, user_id, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user for BugFlow.

    Primary key is a text id (USR-001) from the dataset.
    Login is by email (USERNAME_FIELD = "email").
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        PROJECT_MANAGER = "PROJECT_MANAGER", "Project Manager"
        DEVELOPER = "DEVELOPER", "Developer"
        TESTER = "TESTER", "Tester"

    # --- fields matching architecture.md §4 ---
    user_id = models.CharField(max_length=20, primary_key=True)
    display_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.TESTER)
    is_active = models.BooleanField(default=True)
    # is_staff is needed for the Django admin site
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    # user_id is auto-generated, so we only require display_name for createsuperuser
    REQUIRED_FIELDS = ["display_name"]

    class Meta:
        ordering = ["user_id"]

    def __str__(self):
        return f"{self.user_id} – {self.display_name}"
