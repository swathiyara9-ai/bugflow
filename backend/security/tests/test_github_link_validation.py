"""Milestone 4, Day 3: GitHub link validation tests."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from issues.models import WorkflowState
from security.tests.test_jwt import STRONG_PASSWORD, make_user

User = get_user_model()
REPO = "swathiyara9-ai/bugflow"  # same repo the existing githublink tests use


class GitHubLinkValidationTests(APITestCase):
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
                "project_name": "Link Test Project",
                "description": "For GitHub link tests.",
                "created_date": "2026-11-28",
                "project_manager": pm_id,
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        self.assertIn(p.status_code, (200, 201), p.content)
        i = self.client.post(
            reverse("issue-list-create"),
            {
                "title": "Checkout crash",
                "description": "Crash on click.",
                "issue_type": "Bug",
                "severity": "High",
                "priority": "P2",
                "project": p.data["project_id"],
                "module": "Checkout",
            },
            format="json",
        )
        self.assertIn(i.status_code, (200, 201), i.content)
        self.issue_id = i.data["issue_id"]

    def payload(self, **over):
        data = {
            "issue_id": self.issue_id,
            "repo": REPO,
            "commit_sha": "a1b2c3d",
            "commit_message": "Fix checkout crash",
        }
        data.update(over)
        return {k: v for k, v in data.items() if v is not None}

    def post(self, **over):
        return self.client.post(reverse("github-link"), self.payload(**over), format="json")

    def test_baseline_valid_link_is_created_with_computed_url(self):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["commit_url"], f"https://github.com/{REPO}/commit/a1b2c3d")

    def test_invalid_link_payloads_are_rejected_with_400(self):
        cases = {
            "empty sha": {"commit_sha": ""},
            "blank sha": {"commit_sha": "   "},
            "missing sha": {"commit_sha": None},
            "sha too long": {"commit_sha": "a" * 41},
            "empty message": {"commit_message": ""},
            "missing message": {"commit_message": None},
            "unknown issue": {"issue_id": "BUG-DOES-NOT-EXIST"},
            "missing repo": {"repo": None},
            "repo not connected": {"repo": "someone/else"},
            "repo too long": {"repo": "x" * 201},
        }
        for name, over in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.post(**over).status_code, 400)

    def test_commit_sha_must_be_hex_secure_default(self):
        for sha in ["xyz!", "'; DROP TABLE x; --", "a1b2 c3d", "<script>alert(1)</script>"]:
            with self.subTest(sha=sha):
                self.assertEqual(self.post(commit_sha=sha).status_code, 400)

    def test_commit_url_must_point_to_repo_secure_default(self):
        bad = [
            "https://evil.example.com/x",
            "http://localhost:8000/x",
            f"http://github.com/{REPO}/commit/a1b2c3d",
            f"https://github.com.evil.com/{REPO}/commit/a1b2c3d",
            "https://github.com/other/repo/commit/a1b2c3d",
            "file:///etc/passwd",
            "javascript:alert(1)",
        ]
        for url in bad:
            with self.subTest(url=url):
                self.assertEqual(self.post(commit_url=url).status_code, 400)

    def test_matching_commit_url_is_accepted(self):
        url = f"https://github.com/{REPO}/commit/b2c3d4e"
        r = self.post(commit_sha="b2c3d4e", commit_url=url)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["commit_url"], url)