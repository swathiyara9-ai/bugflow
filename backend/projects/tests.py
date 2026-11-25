"""Tests for the projects API (Phase 3.1 & M3.5 GitHub repo linking)."""

from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from projects.models import Project

User = get_user_model()

PW = "Sup3rSecret!Pass"


def make_user(email, role):
    return User.objects.create_user(
        email=email, password=PW, display_name=email.split("@")[0].title(), role=role
    )


class ProjectAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = make_user("admin@example.org", "ADMIN")
        cls.pm = make_user("pm@example.org", "PROJECT_MANAGER")
        cls.dev = make_user("dev@example.org", "DEVELOPER")
        cls.tester = make_user("tester@example.org", "TESTER")

        cls.project = Project.objects.create(
            project_id="PRJ-001",
            project_name="Online Shopping",
            description="desc",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=cls.pm,
        )

    def login(self, user):
        res = self.client.post(
            reverse("login"), {"email": user.email, "password": PW}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_list_any_logged_in_user(self):
        # Read is open to any logged-in role (prd.md section 5).
        for user in (self.admin, self.pm, self.dev, self.tester):
            self.client.credentials()
            self.login(user)
            res = self.client.get(reverse("project-list-create"))
            self.assertEqual(res.status_code, status.HTTP_200_OK, user.role)

    def test_list_no_token_401(self):
        res = self.client.get(reverse("project-list-create"))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_admin_and_pm_ok(self):
        for user in (self.admin, self.pm):
            self.client.credentials()
            self.login(user)
            res = self.client.post(
                reverse("project-list-create"),
                {
                    "project_name": "Payments",
                    "description": "d",
                    "created_date": "2024-02-01",
                    "lifecycle_status": "ACTIVE",
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED, user.role)

    def test_create_developer_and_tester_403(self):
        for user in (self.dev, self.tester):
            self.client.credentials()
            self.login(user)
            res = self.client.post(
                reverse("project-list-create"),
                {"project_name": "X", "created_date": "2024-02-01"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, user.role)

    def test_workflow_states_list_any_logged_in_user(self):
        self.login(self.dev)
        res = self.client.get(reverse("workflow-states"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_admin_set_github_repo_valid(self):
        """ADMIN can update github_repo with valid owner/repo format."""
        self.login(self.admin)
        res = self.client.patch(
            reverse("project-detail", kwargs={"project_id": self.project.project_id}),
            {"github_repo": "octocat/Hello-World"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.github_repo, "octocat/Hello-World")

    def test_admin_set_github_repo_invalid_format_400(self):
        """ADMIN cannot set github_repo with invalid format (returns 400 Bad Request)."""
        self.login(self.admin)
        res = self.client.patch(
            reverse("project-detail", kwargs={"project_id": self.project.project_id}),
            {"github_repo": "invalid-format-without-slash"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("github_repo", res.data)

    def test_admin_can_clear_github_repo(self):
        """ADMIN can clear github_repo by passing empty string or null."""
        self.project.github_repo = "octocat/Hello-World"
        self.project.save()

        self.login(self.admin)
        res = self.client.patch(
            reverse("project-detail", kwargs={"project_id": self.project.project_id}),
            {"github_repo": ""},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.project.refresh_from_db()
        self.assertIsNone(self.project.github_repo)

    def test_pm_cannot_set_github_repo_403(self):
        """PM cannot set github_repo (returns 403 Forbidden)."""
        self.login(self.pm)
        res = self.client.patch(
            reverse("project-detail", kwargs={"project_id": self.project.project_id}),
            {"github_repo": "pm-org/unauthorized-repo"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_pm_can_update_other_project_fields_200(self):
        """PM can update other project fields like description without touching github_repo."""
        self.login(self.pm)
        res = self.client.patch(
            reverse("project-detail", kwargs={"project_id": self.project.project_id}),
            {"description": "Updated PM description"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.description, "Updated PM description")

    def test_developer_and_tester_cannot_update_project_403(self):
        """DEVELOPER and TESTER cannot update a project."""
        for user in (self.dev, self.tester):
            self.client.credentials()
            self.login(user)
            res = self.client.patch(
                reverse("project-detail", kwargs={"project_id": self.project.project_id}),
                {"description": "Unauthorized attempt"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, user.role)
