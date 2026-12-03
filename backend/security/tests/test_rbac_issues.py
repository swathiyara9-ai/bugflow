"""
Milestone 4, Day 3: Role-Based Access Control (RBAC) & IDOR security tests
for issues, comments, attachments, and GitHub links.

Expected status codes follow docs/prd.md, docs/rules.md, docs/milestone2/rules.md,
docs/milestone2/architecture.md, and docs/milestone3/rules.md.
"""

import shutil
import tempfile
from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from githublink.models import GitHubLink
from issues.models import Issue, WorkflowState
from projects.models import Project

User = get_user_model()
STRONG_PASSWORD = "Sup3rSecret!Pass"
VALID_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


class IssuesRBACSecurityTests(APITestCase):
    """Data-driven RBAC and IDOR tests across issues, comments, attachments, and GitHub links."""

    @classmethod
    def setUpClass(cls):
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._temp_media, ignore_errors=True)

    def setUp(self):
        self.states = {
            "Open": WorkflowState.objects.create(
                state_id="ST-01", state_name="Open", sequence=1, terminal=False
            ),
            "In Progress": WorkflowState.objects.create(
                state_id="ST-02", state_name="In Progress", sequence=2, terminal=False
            ),
            "Testing": WorkflowState.objects.create(
                state_id="ST-03", state_name="Testing", sequence=3, terminal=False
            ),
            "Resolved": WorkflowState.objects.create(
                state_id="ST-04", state_name="Resolved", sequence=4, terminal=False
            ),
            "Closed": WorkflowState.objects.create(
                state_id="ST-05", state_name="Closed", sequence=5, terminal=True
            ),
        }

        self.admin = self._make_user("USR-001", "admin@example.org", "ADMIN")
        self.pm = self._make_user("USR-002", "pm@example.org", "PROJECT_MANAGER")
        self.dev = self._make_user("USR-003", "dev@example.org", "DEVELOPER")
        self.other_dev = self._make_user("USR-004", "other.dev@example.org", "DEVELOPER")
        self.tester = self._make_user("USR-005", "tester@example.org", "TESTER")

        self.project = Project.objects.create(
            project_id="PRJ-001",
            project_name="BugFlow Core",
            created_date=date(2026, 1, 1),
            project_manager=self.pm,
            lifecycle_status="ACTIVE",
        )

        # Primary issue assigned to self.dev, created by self.pm
        self.issue = self._make_issue("BUG-00001", self.pm, self.dev, "Open")
        # Second issue assigned to self.other_dev (for IDOR checks)
        self.other_issue = self._make_issue("BUG-00002", self.pm, self.other_dev, "Open")
        # Tester-owned issue (for Tester own-issue edit check)
        self.tester_issue = self._make_issue("BUG-00003", self.tester, self.dev, "Open")

        self.repo_name = getattr(settings, "GITHUB_REPO", "swathiyara9-ai/bugflow")
        self.github_link = GitHubLink.objects.create(
            issue=self.issue,
            repo=self.repo_name,
            commit_sha="a1b2c3d",
            commit_url=f"https://github.com/{self.repo_name}/commit/a1b2c3d",
            commit_message="Seed commit on dev issue",
            linked_by=self.pm,
        )
        self.other_github_link = GitHubLink.objects.create(
            issue=self.other_issue,
            repo=self.repo_name,
            commit_sha="e4f5g6h",
            commit_url=f"https://github.com/{self.repo_name}/commit/e4f5g6h",
            commit_message="Seed commit on other dev issue",
            linked_by=self.pm,
        )

        self.tokens = {
            "ADMIN": self._login(self.admin.email),
            "PROJECT_MANAGER": self._login(self.pm.email),
            "DEVELOPER": self._login(self.dev.email),
            "TESTER": self._login(self.tester.email),
            "ANON": None,
        }

    def _make_user(self, user_id, email, role):
        return User.objects.create_user(
            user_id=user_id,
            email=email,
            password=STRONG_PASSWORD,
            display_name=email.split("@")[0],
            role=role,
            is_active=True,
        )

    def _make_issue(self, issue_id, created_by, assigned_to, state_name):
        return Issue.objects.create(
            issue_id=issue_id,
            title=f"Issue {issue_id}",
            description="Sample description",
            issue_type="Bug",
            severity="High",
            priority="P1",
            status=self.states[state_name],
            project=self.project,
            created_by=created_by,
            assigned_to=assigned_to,
            component="Auth",
            created_date=date(2026, 1, 2),
            updated_date=date(2026, 1, 2),
        )

    def _login(self, email):
        res = self.client.post(
            reverse("login"),
            {"email": email, "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data["access"]

    def _request(self, role, method, url, data=None, fmt="json"):
        token = self.tokens[role]
        if token:
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        else:
            self.client.credentials()
        payload = data() if callable(data) else data
        fn = getattr(self.client, method.lower())
        if method.upper() in ("GET", "DELETE") and payload is None:
            return fn(url)
        return fn(url, payload, format=fmt)

    def _assert_matrix(self, cases, fmt="json"):
        for role, method, url, payload, expected in cases:
            with self.subTest(role=role, method=method, url=url, expected=expected):
                res = self._request(role, method, url, data=payload, fmt=fmt)
                self.assertEqual(
                    res.status_code,
                    expected,
                    f"{role} {method} {url}: expected {expected}, got {res.status_code} ({getattr(res, 'data', '')})",
                )

    def test_issues_crud_and_assign_rbac(self):
        """List, retrieve, create, update, and assign permissions per role and ANON."""
        list_url = reverse("issue-list-create")
        detail_url = reverse("issue-detail", args=[self.issue.issue_id])
        tester_detail_url = reverse("issue-detail", args=[self.tester_issue.issue_id])
        assign_url = reverse("issue-assign", args=[self.issue.issue_id])

        create_payload = lambda: {
            "title": "New RBAC Bug",
            "description": "Created in RBAC test",
            "issue_type": "Bug",
            "severity": "Medium",
            "priority": "P2",
            "project": self.project.project_id,
            "module": "API",
        }
        patch_payload = {"title": "Updated RBAC Title"}
        assign_payload = {"assigned_to": self.dev.user_id}

        cases = [
            # List issues: all 4 roles 200, ANON 401
            ("ADMIN", "GET", list_url, None, 200),
            ("PROJECT_MANAGER", "GET", list_url, None, 200),
            ("DEVELOPER", "GET", list_url, None, 200),
            ("TESTER", "GET", list_url, None, 200),
            ("ANON", "GET", list_url, None, 401),
            # Retrieve assigned issue: all 4 roles 200, ANON 401
            ("ADMIN", "GET", detail_url, None, 200),
            ("PROJECT_MANAGER", "GET", detail_url, None, 200),
            ("DEVELOPER", "GET", detail_url, None, 200),
            ("TESTER", "GET", detail_url, None, 200),
            ("ANON", "GET", detail_url, None, 401),
            # Create issue: ADMIN/PM/TESTER 201, DEVELOPER 403, ANON 401
            ("ADMIN", "POST", list_url, create_payload, 201),
            ("PROJECT_MANAGER", "POST", list_url, create_payload, 201),
            ("DEVELOPER", "POST", list_url, create_payload, 403),
            ("TESTER", "POST", list_url, create_payload, 201),
            ("ANON", "POST", list_url, create_payload, 401),
            # Update PM-created issue: ADMIN/PM 200, DEVELOPER 403, TESTER 403 (not own), ANON 401
            ("ADMIN", "PATCH", detail_url, patch_payload, 200),
            ("PROJECT_MANAGER", "PATCH", detail_url, patch_payload, 200),
            ("DEVELOPER", "PATCH", detail_url, patch_payload, 403),
            ("TESTER", "PATCH", detail_url, patch_payload, 403),
            ("ANON", "PATCH", detail_url, patch_payload, 401),
            # Update Tester-owned issue: TESTER 200
            ("TESTER", "PATCH", tester_detail_url, patch_payload, 200),
            # Assign issue: ADMIN/PM 200, DEVELOPER 403, TESTER 403, ANON 401
            ("ADMIN", "POST", assign_url, assign_payload, 200),
            ("PROJECT_MANAGER", "POST", assign_url, assign_payload, 200),
            ("DEVELOPER", "POST", assign_url, assign_payload, 403),
            ("TESTER", "POST", assign_url, assign_payload, 403),
            ("ANON", "POST", assign_url, assign_payload, 401),
        ]
        self._assert_matrix(cases)

    def test_issue_status_rbac(self):
        """Status transition permissions per role (forward-only M2+ workflow)."""
        open_admin = self._make_issue("BUG-00010", self.pm, self.dev, "Open")
        open_pm = self._make_issue("BUG-00011", self.pm, self.dev, "Open")
        open_dev = self._make_issue("BUG-00012", self.pm, self.dev, "Open")
        testing_issue = self._make_issue("BUG-00013", self.pm, self.dev, "Testing")
        resolved_issue = self._make_issue("BUG-00014", self.pm, self.dev, "Resolved")

        cases = [
            # Open -> In Progress: ADMIN/PM/assigned DEVELOPER 200, TESTER 403, ANON 401
            ("ADMIN", "POST", reverse("issue-status", args=[open_admin.issue_id]), {"status": "In Progress"}, 200),
            ("PROJECT_MANAGER", "POST", reverse("issue-status", args=[open_pm.issue_id]), {"status": "In Progress"}, 200),
            ("DEVELOPER", "POST", reverse("issue-status", args=[open_dev.issue_id]), {"status": "In Progress"}, 200),
            ("TESTER", "POST", reverse("issue-status", args=[self.issue.issue_id]), {"status": "In Progress"}, 403),
            ("ANON", "POST", reverse("issue-status", args=[self.issue.issue_id]), {"status": "In Progress"}, 401),
            # Testing -> Resolved: assigned DEVELOPER 403, TESTER 200
            ("DEVELOPER", "POST", reverse("issue-status", args=[testing_issue.issue_id]), {"status": "Resolved"}, 403),
            ("TESTER", "POST", reverse("issue-status", args=[testing_issue.issue_id]), {"status": "Resolved"}, 200),
            # Resolved -> Closed: DEVELOPER 403, TESTER 403, PM 200
            ("DEVELOPER", "POST", reverse("issue-status", args=[resolved_issue.issue_id]), {"status": "Closed"}, 403),
            ("TESTER", "POST", reverse("issue-status", args=[resolved_issue.issue_id]), {"status": "Closed"}, 403),
            ("PROJECT_MANAGER", "POST", reverse("issue-status", args=[resolved_issue.issue_id]), {"status": "Closed"}, 200),
        ]
        self._assert_matrix(cases)

    def test_issue_delete_rbac(self):
        """Delete issue: ADMIN/PM 204, DEVELOPER/TESTER 403, ANON 401."""
        del_admin = self._make_issue("BUG-00020", self.pm, self.dev, "Open")
        del_pm = self._make_issue("BUG-00021", self.pm, self.dev, "Open")

        cases = [
            ("ANON", "DELETE", reverse("issue-detail", args=[self.issue.issue_id]), None, 401),
            ("DEVELOPER", "DELETE", reverse("issue-detail", args=[self.issue.issue_id]), None, 403),
            ("TESTER", "DELETE", reverse("issue-detail", args=[self.issue.issue_id]), None, 403),
            ("ADMIN", "DELETE", reverse("issue-detail", args=[del_admin.issue_id]), None, 204),
            ("PROJECT_MANAGER", "DELETE", reverse("issue-detail", args=[del_pm.issue_id]), None, 204),
        ]
        self._assert_matrix(cases)

    def test_comments_rbac(self):
        """List and add comments on an issue visible to the user."""
        url = reverse("issue-comments", args=[self.issue.issue_id])
        cases = [
            ("ADMIN", "GET", url, None, 200),
            ("PROJECT_MANAGER", "GET", url, None, 200),
            ("DEVELOPER", "GET", url, None, 200),
            ("TESTER", "GET", url, None, 200),
            ("ANON", "GET", url, None, 401),
            ("ADMIN", "POST", url, {"body": "Admin comment"}, 201),
            ("PROJECT_MANAGER", "POST", url, {"body": "PM comment"}, 201),
            ("DEVELOPER", "POST", url, {"body": "Dev comment"}, 201),
            ("TESTER", "POST", url, {"body": "Tester comment"}, 201),
            ("ANON", "POST", url, {"body": "Anon comment"}, 401),
        ]
        self._assert_matrix(cases)

    def test_attachments_rbac(self):
        """List and upload attachments on an issue visible to the user."""
        url = reverse("issue-attachments", args=[self.issue.issue_id])
        png_upload = lambda: {
            "file": SimpleUploadedFile("evidence.png", VALID_PNG, content_type="image/png"),
            "description": "RBAC attachment test",
        }
        cases = [
            ("ADMIN", "GET", url, None, 200),
            ("PROJECT_MANAGER", "GET", url, None, 200),
            ("DEVELOPER", "GET", url, None, 200),
            ("TESTER", "GET", url, None, 200),
            ("ANON", "GET", url, None, 401),
            ("ADMIN", "POST", url, png_upload, 201),
            ("PROJECT_MANAGER", "POST", url, png_upload, 201),
            ("DEVELOPER", "POST", url, png_upload, 201),
            ("TESTER", "POST", url, png_upload, 201),
            ("ANON", "POST", url, png_upload, 401),
        ]
        self._assert_matrix(cases, fmt="multipart")

    def test_github_links_rbac(self):
        """List GitHub refs, link a commit, and delete a link per role."""
        refs_url = reverse("issue-github-refs", args=[self.issue.issue_id])
        link_url = reverse("github-link")
        link_payload = lambda: {
            "issue_id": self.issue.issue_id,
            "repo": self.repo_name,
            "commit_sha": "deadbeef",
            "commit_message": "Fix RBAC issue",
        }

        link_for_admin_del = GitHubLink.objects.create(
            issue=self.issue,
            repo=self.repo_name,
            commit_sha="1111111",
            commit_url=f"https://github.com/{self.repo_name}/commit/1111111",
            commit_message="Admin delete target",
            linked_by=self.pm,
        )
        link_for_pm_del = GitHubLink.objects.create(
            issue=self.issue,
            repo=self.repo_name,
            commit_sha="2222222",
            commit_url=f"https://github.com/{self.repo_name}/commit/2222222",
            commit_message="PM delete target",
            linked_by=self.pm,
        )

        cases = [
            # List issue GitHub links: all 4 roles 200, ANON 401
            ("ADMIN", "GET", refs_url, None, 200),
            ("PROJECT_MANAGER", "GET", refs_url, None, 200),
            ("DEVELOPER", "GET", refs_url, None, 200),
            ("TESTER", "GET", refs_url, None, 200),
            ("ANON", "GET", refs_url, None, 401),
            # Link commit: ADMIN/PM 201, DEVELOPER/TESTER 403, ANON 401
            ("ADMIN", "POST", link_url, link_payload, 201),
            ("PROJECT_MANAGER", "POST", link_url, link_payload, 201),
            ("DEVELOPER", "POST", link_url, link_payload, 403),
            ("TESTER", "POST", link_url, link_payload, 403),
            ("ANON", "POST", link_url, link_payload, 401),
            # Delete link: DEVELOPER/TESTER 403, ANON 401, ADMIN/PM 204
            ("ANON", "DELETE", reverse("github-link-delete", args=[self.github_link.id]), None, 401),
            ("DEVELOPER", "DELETE", reverse("github-link-delete", args=[self.github_link.id]), None, 403),
            ("TESTER", "DELETE", reverse("github-link-delete", args=[self.github_link.id]), None, 403),
            ("ADMIN", "DELETE", reverse("github-link-delete", args=[link_for_admin_del.id]), None, 204),
            ("PROJECT_MANAGER", "DELETE", reverse("github-link-delete", args=[link_for_pm_del.id]), None, 204),
        ]
        self._assert_matrix(cases)

    def test_developer_idor_returns_404(self):
        """
        IDOR checks: a DEVELOPER requesting an issue assigned to ANOTHER developer
        (and its comments, attachments, status, and GitHub links) must receive 404
        per rules.md §7, milestone2/architecture.md §5, and milestone2/test-cases.md SEC-M2-04.
        """
        other_id = self.other_issue.issue_id
        png_upload = lambda: {
            "file": SimpleUploadedFile("idor.png", VALID_PNG, content_type="image/png"),
        }
        cases = [
            ("DEVELOPER", "GET", reverse("issue-detail", args=[other_id]), None, 404),
            ("DEVELOPER", "POST", reverse("issue-status", args=[other_id]), {"status": "In Progress"}, 404),
            ("DEVELOPER", "GET", reverse("issue-comments", args=[other_id]), None, 404),
            ("DEVELOPER", "POST", reverse("issue-comments", args=[other_id]), {"body": "IDOR probe"}, 404),
            ("DEVELOPER", "GET", reverse("issue-github-refs", args=[other_id]), None, 404),
        ]
        self._assert_matrix(cases)

        attachment_cases = [
            ("DEVELOPER", "GET", reverse("issue-attachments", args=[other_id]), None, 404),
            ("DEVELOPER", "POST", reverse("issue-attachments", args=[other_id]), png_upload, 404),
        ]
        self._assert_matrix(attachment_cases, fmt="multipart")

        # Also confirm the list endpoint excludes the other developer's issue
        res = self._request("DEVELOPER", "GET", reverse("issue-list-create"))
        self.assertEqual(res.status_code, 200)
        ids = {row["issue_id"] for row in res.data["results"]}
        self.assertIn(self.issue.issue_id, ids)
        self.assertNotIn(other_id, ids)
