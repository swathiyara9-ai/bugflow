"""Milestone 4, Day 3: stored-XSS and field-validation tests (part B)."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from issues.models import WorkflowState

from security.tests.test_jwt import STRONG_PASSWORD, make_user

User = get_user_model()
XSS = [
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    "\"><svg onload=alert(1)>",
]


class StoredXssAndValidationTests(APITestCase):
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
        
        make_user("admin@example.org", "ADMIN")
        make_user("pm@example.org", "PROJECT_MANAGER")
        pm_id = User.objects.get(email="pm@example.org").user_id
        r = self.client.post(
            reverse("login"),
            {"email": "admin@example.org", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        p = self.client.post(
            reverse("project-list-create"),
            {
                "project_name": "Security Test Project",
                "description": "For security tests.",
                "created_date": "2026-11-28",
                "project_manager": pm_id,
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        self.assertIn(p.status_code, (200, 201), p.content)
        self.project_id = p.data["project_id"]

    def issue_payload(self, **over):
        data = {
            "title": "Payment timeout",
            "description": "Times out after 30 seconds.",
            "issue_type": "Bug",
            "severity": "High",
            "priority": "P2",
            "project": self.project_id,
            "module": "Checkout",
        }
        data.update(over)
        return {k: v for k, v in data.items() if v is not None}

    def sprint_payload(self, **over):
        data = {
            "project": self.project_id,
            "sprint_name": "Sprint 1",
            "goal": "Goal",
            "start_date": "2026-12-01",
            "end_date": "2026-12-14",
        }
        data.update(over)
        return {k: v for k, v in data.items() if v is not None}

    def test_baseline_valid_issue_is_accepted(self):
        r = self.client.post(reverse("issue-list-create"), self.issue_payload(), format="json")
        self.assertIn(r.status_code, (200, 201), r.content)

    def test_xss_strings_in_issues_are_returned_as_plain_data(self):
        for vec in XSS:
            with self.subTest(vector=vec):
                r = self.client.post(
                    reverse("issue-list-create"),
                    self.issue_payload(title=vec, description=vec),
                    format="json",
                )
                self.assertIn(r.status_code, (200, 201), r.content)
                d = self.client.get(reverse("issue-detail", kwargs={"issue_id": r.data["issue_id"]}))
                self.assertEqual(d.status_code, 200)
                self.assertTrue(d["Content-Type"].startswith("application/json"))
                self.assertEqual(d.data["title"], vec)
                self.assertEqual(d.data["description"], vec)

    def test_xss_strings_in_sprints_are_returned_as_plain_data(self):
        for i, vec in enumerate(XSS):
            with self.subTest(vector=vec):
                r = self.client.post(
                    reverse("sprint-list"),
                    self.sprint_payload(
                        sprint_name=vec,
                        goal=vec,
                        start_date=f"2026-12-{10 + i * 3:02d}",
                        end_date=f"2026-12-{12 + i * 3:02d}",
                    ),
                    format="json",
                )
                self.assertIn(r.status_code, (200, 201), r.content)
                self.assertEqual(r.data["sprint_name"], vec)

    def test_invalid_issue_payloads_are_rejected_with_400(self):
        cases = {
            "missing title": {"title": None},
            "blank title": {"title": ""},
            "title too long": {"title": "x" * 5000},
            "invalid issue_type": {"issue_type": "NotAType"},
            "invalid severity": {"severity": "NotASeverity"},
            "invalid priority": {"priority": "P99"},
            "unknown project": {"project": "PRJ-DOES-NOT-EXIST"},
            "title wrong type": {"title": ["a", "b"]},
            "missing module": {"module": None},
        }
        for name, over in cases.items():
            with self.subTest(case=name):
                r = self.client.post(reverse("issue-list-create"), self.issue_payload(**over), format="json")
                self.assertEqual(r.status_code, 400, r.content)

    def test_invalid_sprint_payloads_are_rejected_with_400(self):
        cases = {
            "missing name": {"sprint_name": None},
            "end before start": {"start_date": "2026-12-20", "end_date": "2026-12-10"},
            "impossible date": {"start_date": "2026-02-31"},
            "not a date": {"end_date": "tomorrow"},
            "unknown project": {"project": "PRJ-DOES-NOT-EXIST"},
        }
        for name, over in cases.items():
            with self.subTest(case=name):
                r = self.client.post(reverse("sprint-list"), self.sprint_payload(**over), format="json")
                self.assertEqual(r.status_code, 400, r.content)