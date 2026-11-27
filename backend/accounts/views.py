"""
Authentication views for BugFlow (architecture.md section 5).

- POST /api/auth/login/    {email, password} -> {access, refresh, user}
- POST /api/auth/register/ {display_name, email, password, confirm_password} -> creates a TESTER
- POST /api/auth/refresh/  {refresh} -> {access}   (SimpleJWT built-in)
- GET  /api/auth/me/       -> the current user + role (needs a token)

Login and refresh use djangorestframework-simplejwt. We add the user's role to
the JWT as a custom claim and return a small user object on login.
"""

from django.contrib.auth import authenticate
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from core.permissions import IsAdmin, IsAdminOrPM

from .models import User
from .serializers import (
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    RegisterSerializer,
    UserProfileUpdateSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    """Public self-registration. Always creates a TESTER."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Return the created user (no password/hash ever leaves the server).
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    Public login with email + password.

    Returns access + refresh JWTs and a small user object. The role is added as
    a custom claim on the tokens. Inactive users and wrong credentials both get
    401 with a clear message (never a password echo).
    """

    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "")
        password = request.data.get("password", "")

        # authenticate() checks the password against the stored hash and also
        # rejects inactive users (ModelBackend returns None for is_active=False).
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Build the JWT pair. SimpleJWT already puts the user's user_id in the
        # token (we configured USER_ID_FIELD/CLAIM in settings). We add the
        # role as an extra claim so the frontend can read it.
        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        access = refresh.access_token
        access["role"] = user.role

        return Response(
            {
                "access": str(access),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    """Return or update the currently authenticated user + role (needs a valid token)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(
            request.user, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """
    POST /api/auth/change-password/
    Change password for the currently authenticated user.
    Verifies current password, applies Django password validators,
    and returns fresh JWT tokens so the user remains logged in.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        access = refresh.access_token
        access["role"] = user.role

        return Response(
            {
                "detail": "Password changed successfully.",
                "access": str(access),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# User management (Phase 2.2) – admin-only, with one PM exception
# ---------------------------------------------------------------------------

class UserListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/users/            list users (ADMIN: anyone; PM: developers only)
    POST /api/users/            create a user (ADMIN only)

    Per prd.md section 5: managing users is ADMIN-only, EXCEPT that a PM may
    fetch the developer list (GET ?role=DEVELOPER) for the assignment dropdown.
    """

    serializer_class = UserSerializer
    queryset = User.objects.all().order_by("user_id")

    def get_permissions(self):
        # Everyone must be logged in. Only an ADMIN may create; listing is open
        # to ADMIN and PM (the PM restriction is enforced in get() below).
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated(), IsAdminOrPM()]

    def get(self, request, *args, **kwargs):
        # A PM may only request the developer list; anything else is 403.
        if request.user.role == "PROJECT_MANAGER":
            if request.query_params.get("role") != "DEVELOPER":
                return Response(
                    {"detail": "Project Managers may only list developers."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        qs = User.objects.all().order_by("user_id")
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        return qs

    def post(self, request, *args, **kwargs):
        # ADMIN-only (checked in get_permissions). An admin may set the role.
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/users/{user_id}/   view one user (ADMIN only)
    PATCH  /api/users/{user_id}/   edit one user, incl. role (ADMIN only)
    DELETE /api/users/{user_id}/   delete, or deactivate if the user has issues
    """

    serializer_class = UserSerializer
    queryset = User.objects.all()
    lookup_field = "user_id"
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = AdminUserUpdateSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)

    def delete(self, request, *args, **kwargs):
        instance = self.get_object()
        # Import here (not at the top) to avoid a cross-app import at load time.
        from issues.models import Issue

        # If the user created or is assigned to any issue, don't hard-delete:
        # deactivate instead, so history is not lost (rules.md / prd.md section 5).
        has_issues = (
            Issue.objects.filter(created_by=instance).exists()
            or Issue.objects.filter(assigned_to=instance).exists()
        )
        if has_issues:
            instance.is_active = False
            instance.save(update_fields=["is_active"])
            return Response(
                {"detail": "User has related issues and was deactivated instead of deleted."},
                status=status.HTTP_200_OK,
            )
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

