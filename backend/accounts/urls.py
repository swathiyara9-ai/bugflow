"""
URL routes for the accounts app.

Mounted under /api/ by config/urls.py via core.urls, so the full paths are:
  /api/auth/register/  /api/auth/login/  /api/auth/refresh/  /api/auth/me/
  /api/users/          /api/users/<user_id>/

Everything is protected by default (settings: IsAuthenticated) except the auth
views, which set AllowAny themselves.
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    # --- Auth (public) ---
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    # SimpleJWT's built-in refresh: POST {refresh} -> {access}
    path("auth/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("auth/change-password/", views.ChangePasswordView.as_view(), name="change-password"),
    # --- User management (admin, plus PM developer list) ---
    path("users/", views.UserListCreateView.as_view(), name="user-list-create"),
    path("users/<str:user_id>/", views.UserDetailView.as_view(), name="user-detail"),
]
