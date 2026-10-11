"""
Accounts models.

The full custom User model (AbstractBaseUser + PermissionsMixin) will be
built in Phase 1.2. For now we define a minimal placeholder so that
AUTH_USER_MODEL = "accounts.User" passes Django's system check.
"""

from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Placeholder custom user – extended in Phase 1.2."""

    class Meta:
        # Use the default table name for now; Phase 1.2 will set db_table.
        pass
