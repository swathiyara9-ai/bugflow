"""Tests for the projects API (Phase 3.1)."""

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
        cls.project = Project.objects.create(
            project_id="PRJ-001",
            project_name="Online Shopping",
            description="desc",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        cls.admin = make_user("admin@example.org", "ADMIN")
        cls.pm = make_user("pm@example.org", "PROJECT_MANAGER")
        cls.dev = make_user("dev@example.org", "DEVELOPER")
        cls.tester = make_user("tester@example.org", "TESTER")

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

