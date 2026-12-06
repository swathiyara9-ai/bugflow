"""Milestone 4, Day 5: tests for GET /api/analytics/fix-rate/ (bug fix rate)."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from issues.models import Issue, WorkflowState
from security.tests.test_jwt import STRONG_PASSWORD, make_user

User = get_user_model()


class FixRateAnalyticsTests(APITestCase):
    def login(self, email):
        r = self.client.post(
            reverse("login"), {"email": email, "password": STRONG_PASSWORD}, format="json"
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def setUp(self):
        for sid, name, seq, term in [
            ("ST-01", "Open", 1, False),
            ("ST-02", "In Progress", 2, False),
            ("ST-03", "Testing", 3, False),
            ("ST-04", "Resolved", 4, True),
            ("ST-05", "Closed", 5, True),
        ]:
            WorkflowState.objects.get_or_create(
                state_id=sid,
                defaults={"state_name": name, "sequence": seq, "terminal": term},
            )
        for email, role in [
            ("admin@example.org", "ADMIN"),
            ("pm@example.org", "PROJECT_MANAGER"),
            ("pm2@example.org", "PROJECT_MANAGER"),
            ("dev@example.org", "DEVELOPER"),
        ]:
            make_user(email, role)
        pm_id = User.objects.get(email="pm@example.org").user_id
        self.login("admin@example.org")
        p = self.client.post(
            reverse("project-list-create"),
            {
                "project_name": "Fix Rate Project",
                "description": "For fix-rate tests.",
                "created_date": "2026-11-28",
                "project_manager": pm_id,
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        self.assertIn(p.status_code, (200, 201), p.content)
        self.project_id = p.data["project_id"]
        ids = []
        for n in range(4):
            i = self.client.post(
                reverse("issue-list-create"),
                {
                    "title": f"Fix rate issue {n}",
                    "description": "Test issue.",
                    "issue_type": "Bug",
                    "severity": "High",
                    "priority": "P2",
                    "project": self.project_id,
                    "module": "Checkout",
                },
                format="json",
            )
            self.assertIn(i.status_code, (200, 201), i.content)
            ids.append(i.data["issue_id"])
        # one Resolved, one Closed, two stay Open
        Issue.objects.filter(issue_id=ids[0]).update(status_id="Resolved")
        Issue.objects.filter(issue_id=ids[1]).update(status_id="Closed")
        self.url = reverse("analytics-fix-rate")

    def test_admin_overall_and_per_project(self):
        self.login("admin@example.org")
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(
            r.data["overall"],
            {"total": 4, "resolved": 1, "closed": 1, "fixed": 2, "fix_rate_percent": 50.0},
        )
        self.assertEqual(len(r.data["per_project"]), 1)
        row = r.data["per_project"][0]
        self.assertEqual(row["project_id"], self.project_id)
        self.assertEqual(row["fix_rate_percent"], 50.0)

    def test_project_filter_returns_that_project_only(self):
        self.login("admin@example.org")
        r = self.client.get(self.url, {"project": self.project_id})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["overall"]["total"], 4)
        self.assertEqual(r.data["per_project"], [])

    def test_pm_sees_only_managed_projects(self):
        self.login("pm@example.org")
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["overall"]["total"], 4)
        self.login("pm2@example.org")
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["overall"]["total"], 0)
        self.assertEqual(r.data["overall"]["fix_rate_percent"], 0.0)
        self.assertEqual(r.data["per_project"], [])

    def test_developer_and_anonymous_are_refused(self):
        self.login("dev@example.org")
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.credentials()
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_matches_status_breakdown_endpoint(self):
        self.login("admin@example.org")
        sb = self.client.get(reverse("analytics-status-breakdown"))
        fr = self.client.get(self.url)
        self.assertEqual(sb.status_code, 200)
        self.assertEqual(fr.data["overall"]["total"], sb.data["total"])
        self.assertEqual(fr.data["overall"]["fixed"], sb.data["resolved"] + sb.data["closed"])