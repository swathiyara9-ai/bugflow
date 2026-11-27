"""
Tests for Phase 2.1 (auth) and Phase 2.2 (roles + user management).

Uses Django's APITestCase. These tests do NOT need the dataset import; they
create their own users so they run fast and independently.
"""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

# A password that passes Django's validators (length, not common, not numeric).
STRONG_PASSWORD = "Sup3rSecret!Pass"


def make_user(email, role, password=STRONG_PASSWORD, display_name=None, is_active=True):
    """Helper: create a user with a hashed password and a chosen role."""
    return User.objects.create_user(
        email=email,
        password=password,
        display_name=display_name or email.split("@")[0],
        role=role,
        is_active=is_active,
    )


class AuthTests(APITestCase):
    """Phase 2.1 – register, login, refresh, me."""

    def setUp(self):
        self.register_url = reverse("register")
        self.login_url = reverse("login")
        self.refresh_url = reverse("token-refresh")
        self.me_url = reverse("me")
        self.change_password_url = reverse("change-password")

    # --- register ---

    def test_register_ok_creates_tester(self):
        res = self.client.post(
            self.register_url,
            {
                "display_name": "New Tester",
                "email": "new.tester@example.org",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="new.tester@example.org")
        self.assertEqual(user.role, "TESTER")
        # Password is stored hashed, never in plain text, and never in the reply.
        self.assertNotEqual(user.password, STRONG_PASSWORD)
        self.assertNotIn("password", res.data)

    def test_register_duplicate_email_400(self):
        make_user("dup@example.org", "TESTER")
        res = self.client.post(
            self.register_url,
            {
                "display_name": "Dup",
                "email": "dup@example.org",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_password_mismatch_400(self):
        res = self.client.post(
            self.register_url,
            {
                "display_name": "Mismatch",
                "email": "mismatch@example.org",
                "password": STRONG_PASSWORD,
                "confirm_password": "Different1!Pass",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password_400(self):
        res = self.client.post(
            self.register_url,
            {
                "display_name": "Weak",
                "email": "weak@example.org",
                "password": "123",
                "confirm_password": "123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_cannot_set_its_own_role(self):
        # Even if a client sends "role": "ADMIN", the account must be a TESTER.
        res = self.client.post(
            self.register_url,
            {
                "display_name": "Sneaky",
                "email": "sneaky@example.org",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
                "role": "ADMIN",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="sneaky@example.org")
        self.assertEqual(user.role, "TESTER")

    # --- login ---

    def test_login_ok_for_each_role(self):
        for role in ["ADMIN", "PROJECT_MANAGER", "DEVELOPER", "TESTER"]:
            email = f"{role.lower()}@example.org"
            make_user(email, role)
            res = self.client.post(
                self.login_url,
                {"email": email, "password": STRONG_PASSWORD},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK, role)
            self.assertIn("access", res.data)
            self.assertIn("refresh", res.data)
            self.assertEqual(res.data["user"]["role"], role)

    def test_login_token_contains_role_claim(self):
        make_user("dev@example.org", "DEVELOPER")
        res = self.client.post(
            self.login_url,
            {"email": "dev@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Decode the access token and check the custom 'role' claim is present.
        from rest_framework_simplejwt.tokens import AccessToken

        token = AccessToken(res.data["access"])
        self.assertEqual(token["role"], "DEVELOPER")

    def test_login_wrong_password_401(self):
        make_user("wp@example.org", "TESTER")
        res = self.client.post(
            self.login_url,
            {"email": "wp@example.org", "password": "totally-wrong"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_unknown_email_401(self):
        res = self.client.post(
            self.login_url,
            {"email": "ghost@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_login(self):
        make_user("inactive@example.org", "TESTER", is_active=False)
        res = self.client.post(
            self.login_url,
            {"email": "inactive@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_new_access(self):
        make_user("refresh@example.org", "TESTER")
        login = self.client.post(
            self.login_url,
            {"email": "refresh@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        res = self.client.post(
            self.refresh_url, {"refresh": login.data["refresh"]}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)

    # --- me ---

    def test_me_with_token_ok(self):
        make_user("me@example.org", "PROJECT_MANAGER")
        login = self.client.post(
            self.login_url,
            {"email": "me@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], "me@example.org")
        self.assertEqual(res.data["role"], "PROJECT_MANAGER")

    def test_me_without_token_401(self):
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_with_tampered_token_401(self):
        make_user("tamper@example.org", "TESTER")
        login = self.client.post(
            self.login_url,
            {"email": "tamper@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        # Flip the last character to make the signature invalid.
        bad = login.data["access"][:-1] + ("a" if login.data["access"][-1] != "a" else "b")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {bad}")
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- me PATCH (profile update) ---

    def test_update_profile_display_name_success(self):
        user = make_user("profile@example.org", "DEVELOPER", display_name="Old Name")
        login = self.client.post(
            self.login_url,
            {"email": "profile@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"display_name": "Updated Name"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["display_name"], "Updated Name")
        user.refresh_from_db()
        self.assertEqual(user.display_name, "Updated Name")

    def test_update_profile_name_alias_success(self):
        user = make_user("alias@example.org", "TESTER", display_name="Alias Old")
        login = self.client.post(
            self.login_url,
            {"email": "alias@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"name": "Alias New"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["display_name"], "Alias New")
        user.refresh_from_db()
        self.assertEqual(user.display_name, "Alias New")

    def test_update_profile_rejects_role_change_400(self):
        user = make_user("rolechange@example.org", "DEVELOPER")
        login = self.client.post(
            self.login_url,
            {"email": "rolechange@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"display_name": "Attempt", "role": "ADMIN"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertEqual(user.role, "DEVELOPER")

    def test_update_profile_rejects_email_change_400(self):
        user = make_user("emailchange@example.org", "DEVELOPER")
        login = self.client.post(
            self.login_url,
            {"email": "emailchange@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"display_name": "Attempt", "email": "hacked@example.org"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertEqual(user.email, "emailchange@example.org")

    def test_update_profile_rejects_id_change_400(self):
        user = make_user("idchange@example.org", "DEVELOPER")
        login = self.client.post(
            self.login_url,
            {"email": "idchange@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"display_name": "Attempt", "user_id": "USR-999"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertNotEqual(user.user_id, "USR-999")

    def test_update_profile_empty_name_400(self):
        make_user("emptyname@example.org", "DEVELOPER")
        login = self.client.post(
            self.login_url,
            {"email": "emptyname@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.patch(
            self.me_url,
            {"display_name": "   "},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_profile_unauthenticated_401(self):
        res = self.client.patch(
            self.me_url,
            {"display_name": "Ghost"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- change password ---

    def test_change_password_success(self):
        new_password = "BrandNew#SecurePass123"
        user = make_user("changepw@example.org", "DEVELOPER")
        login = self.client.post(
            self.login_url,
            {"email": "changepw@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.post(
            self.change_password_url,
            {
                "current_password": STRONG_PASSWORD,
                "new_password": new_password,
                "confirm_password": new_password,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

        # Login with old password must fail
        old_login = self.client.post(
            self.login_url,
            {"email": "changepw@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(old_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login with new password must succeed
        new_login = self.client.post(
            self.login_url,
            {"email": "changepw@example.org", "password": new_password},
            format="json",
        )
        self.assertEqual(new_login.status_code, status.HTTP_200_OK)

    def test_change_password_wrong_current_password_400(self):
        make_user("wrongpw@example.org", "TESTER")
        login = self.client.post(
            self.login_url,
            {"email": "wrongpw@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.post(
            self.change_password_url,
            {
                "current_password": "IncorrectPassword123!",
                "new_password": "BrandNew#SecurePass123",
                "confirm_password": "BrandNew#SecurePass123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("current_password", res.data)

    def test_change_password_weak_password_400(self):
        make_user("weakpw@example.org", "TESTER")
        login = self.client.post(
            self.login_url,
            {"email": "weakpw@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.post(
            self.change_password_url,
            {
                "current_password": STRONG_PASSWORD,
                "new_password": "123",
                "confirm_password": "123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", res.data)

    def test_change_password_mismatched_confirmation_400(self):
        make_user("mismatchpw@example.org", "TESTER")
        login = self.client.post(
            self.login_url,
            {"email": "mismatchpw@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        res = self.client.post(
            self.change_password_url,
            {
                "current_password": STRONG_PASSWORD,
                "new_password": "BrandNew#SecurePass123",
                "confirm_password": "Different#SecurePass123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("confirm_password", res.data)

    def test_change_password_unauthenticated_401(self):
        res = self.client.post(
            self.change_password_url,
            {
                "current_password": STRONG_PASSWORD,
                "new_password": "BrandNew#SecurePass123",
                "confirm_password": "BrandNew#SecurePass123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


# ==========================================================================
# Phase 5.1 – test-coverage audit additions (no app code changed).
# ==========================================================================


class AuthAuditTests(APITestCase):
    """AUTH-12, SEC-01 – login validation and no-password-leak checks."""

    def setUp(self):
        self.login_url = reverse("login")
        self.me_url = reverse("me")
        self.users_url = reverse("user-list-create")
        self.admin = make_user("audit-admin@example.org", "ADMIN")

    def test_login_empty_fields_rejected_without_tokens(self):
        # AUTH-12: empty email/password must fail; no tokens may be issued.
        # NOTE: the API answers 401 here (authenticate() cannot tell an empty
        # login from a wrong one) — the "400 / form validation" wording in
        # test-cases.md describes the expected frontend behaviour.
        for payload in (
            {"email": "", "password": ""},
            {"email": "", "password": STRONG_PASSWORD},
            {"email": "audit-admin@example.org", "password": ""},
        ):
            with self.subTest(payload={k: ("<blank>" if not v else v) for k, v in payload.items()}):
                res = self.client.post(self.login_url, payload, format="json")
                self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
                self.assertNotIn("access", res.data)
                self.assertNotIn("refresh", res.data)

    def test_user_list_and_me_never_expose_password(self):
        # SEC-01: the users list and /me must not contain a password field.
        login(self.client, self.admin.email)
        for res in (self.client.get(self.users_url), self.client.get(self.me_url)):
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            body = res.data["results"] if "results" in res.data else [res.data]
            for row in body:
                self.assertNotIn("password", row)


def login(client, email, password=STRONG_PASSWORD):
    """Log in and set the Bearer token on the test client. Returns the response."""
    res = client.post(
        reverse("login"), {"email": email, "password": password}, format="json"
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return res


class UserManagementTests(APITestCase):
    """Phase 2.2 – the admin-only users API and the PM developer-list exception."""

    def setUp(self):
        self.users_url = reverse("user-list-create")
        # Users to act as callers.
        self.admin = make_user("boss@example.org", "ADMIN")
        self.pm = make_user("pm@example.org", "PROJECT_MANAGER")
        self.dev = make_user("dev1@example.org", "DEVELOPER")
        self.tester = make_user("tester1@example.org", "TESTER")

    # --- list ---

    def test_users_list_admin_ok(self):
        login(self.client, self.admin.email)
        res = self.client.get(self.users_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_users_list_pm_developers_only_ok(self):
        # A PM may fetch the developer list (for the assignment dropdown).
        login(self.client, self.pm.email)
        res = self.client.get(self.users_url, {"role": "DEVELOPER"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        for row in res.data["results"]:
            self.assertEqual(row["role"], "DEVELOPER")

    def test_users_list_pm_other_role_403(self):
        # A PM asking for anything other than developers is forbidden.
        login(self.client, self.pm.email)
        res = self.client.get(self.users_url)  # no role filter -> not allowed
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_users_list_developer_403(self):
        login(self.client, self.dev.email)
        res = self.client.get(self.users_url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_users_list_tester_403(self):
        login(self.client, self.tester.email)
        res = self.client.get(self.users_url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_users_list_no_token_401(self):
        self.client.credentials()  # clear any auth
        res = self.client.get(self.users_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- create ---

    def test_users_create_admin_ok(self):
        login(self.client, self.admin.email)
        res = self.client.post(
            self.users_url,
            {
                "display_name": "Fresh Dev",
                "email": "fresh.dev@example.org",
                "role": "DEVELOPER",
                "password": STRONG_PASSWORD,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["role"], "DEVELOPER")

    def test_users_create_pm_403(self):
        login(self.client, self.pm.email)
        res = self.client.post(
            self.users_url,
            {
                "display_name": "Nope",
                "email": "nope@example.org",
                "password": STRONG_PASSWORD,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_users_create_no_token_401(self):
        self.client.credentials()
        res = self.client.post(
            self.users_url,
            {
                "display_name": "Nope",
                "email": "nope2@example.org",
                "password": STRONG_PASSWORD,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)



    # --- detail: get / patch / delete ---

    def test_user_detail_get_admin_ok(self):
        login(self.client, self.admin.email)
        res = self.client.get(reverse("user-detail", args=[self.dev.user_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["user_id"], self.dev.user_id)

    def test_user_detail_get_pm_403(self):
        login(self.client, self.pm.email)
        res = self.client.get(reverse("user-detail", args=[self.dev.user_id]))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_role_change_only_by_admin(self):
        # PM tries to promote a developer -> 403, role unchanged.
        login(self.client, self.pm.email)
        res = self.client.patch(
            reverse("user-detail", args=[self.dev.user_id]),
            {"role": "ADMIN"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.dev.refresh_from_db()
        self.assertEqual(self.dev.role, "DEVELOPER")

        # ADMIN changes the same role -> 200, role updated.
        login(self.client, self.admin.email)
        res = self.client.patch(
            reverse("user-detail", args=[self.dev.user_id]),
            {"role": "PROJECT_MANAGER"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.dev.refresh_from_db()
        self.assertEqual(self.dev.role, "PROJECT_MANAGER")

    def test_user_delete_without_issues_deletes(self):
        # This tester has no issues, so a DELETE removes the row (204).
        login(self.client, self.admin.email)
        res = self.client.delete(reverse("user-detail", args=[self.tester.user_id]))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.tester.user_id).exists())

    def test_user_delete_with_issues_deactivates(self):
        # Give the developer an issue, then DELETE should deactivate, not delete.
        from projects.models import Project
        from issues.models import WorkflowState, Issue

        state = WorkflowState.objects.create(
            state_id="ST-01", state_name="Open", sequence=1, terminal=False
        )
        project = Project.objects.create(
            project_id="PRJ-999",
            project_name="Temp",
            created_date="2024-01-01",
            lifecycle_status="ACTIVE",
        )
        Issue.objects.create(
            issue_id="BUG-99999",
            title="t",
            description="d",
            issue_type="Bug",
            severity="Low",
            priority="P3",
            status=state,
            project=project,
            created_by=self.dev,
            assigned_to=self.dev,
        )
        login(self.client, self.admin.email)
        res = self.client.delete(reverse("user-detail", args=[self.dev.user_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.dev.refresh_from_db()
        self.assertTrue(User.objects.filter(pk=self.dev.user_id).exists())  # still there
        self.assertFalse(self.dev.is_active)  # but deactivated

    def test_user_delete_no_token_401(self):
        self.client.credentials()
        res = self.client.delete(reverse("user-detail", args=[self.tester.user_id]))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

