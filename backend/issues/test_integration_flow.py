"""
Milestone 4 Day 1 - Integration Test.

Runs an end-to-end integration workflow through the real API endpoints with four
distinct user roles (Admin, Project Manager, Developer, Tester):
  1. Create project (Admin / PM)
  2. Create issue (Tester)
  3. Assign issue to Developer (PM)
  4. Add comment (Developer)
  5. Upload attachment (Tester)
  6. Add issue to sprint (PM)
  7. Start sprint (PM)
  8. Move issue through allowed statuses with correct roles:
     - Open -> In Progress (Developer)
     - In Progress -> Testing (Developer)
     - Testing -> Resolved (Tester)
     - Resolved -> Closed (PM)
  9. Verify reports and analytics counts include the issue

Negative tests:
  - Developer cannot create a project (403)
  - Invalid status jump is rejected (400)
  - Unauthenticated requests get 401
"""

import shutil
import tempfile
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from issues.models import WorkflowState

User = get_user_model()
TEST_PASSWORD = "Sup3rSecret!Pass"
VALID_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


class Milestone4IntegrationFlowTests(APITestCase):
    """
    End-to-end integration workflow tests validating multi-role collaboration
    across projects, issues, comments, attachments, sprints, workflow transitions,
    and reports/analytics.
    """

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
        # Ensure all required workflow states exist
        self.st_open, _ = WorkflowState.objects.get_or_create(
            state_id="ST-01",
            defaults={"state_name": "Open", "sequence": 1, "terminal": False},
        )
        self.st_prog, _ = WorkflowState.objects.get_or_create(
            state_id="ST-02",
            defaults={"state_name": "In Progress", "sequence": 2, "terminal": False},
        )
        self.st_test, _ = WorkflowState.objects.get_or_create(
            state_id="ST-03",
            defaults={"state_name": "Testing", "sequence": 3, "terminal": False},
        )
        self.st_res, _ = WorkflowState.objects.get_or_create(
            state_id="ST-04",
            defaults={"state_name": "Resolved", "sequence": 4, "terminal": True},
        )
        self.st_closed, _ = WorkflowState.objects.get_or_create(
            state_id="ST-05",
            defaults={"state_name": "Closed", "sequence": 5, "terminal": True},
        )

        # Create 4 distinct users representing each role
        self.admin = User.objects.create_user(
            email="m4.admin@example.org",
            password=TEST_PASSWORD,
            display_name="M4 Admin",
            role="ADMIN",
        )
        self.pm = User.objects.create_user(
            email="m4.pm@example.org",
            password=TEST_PASSWORD,
            display_name="M4 Project Manager",
            role="PROJECT_MANAGER",
        )
        self.developer = User.objects.create_user(
            email="m4.developer@example.org",
            password=TEST_PASSWORD,
            display_name="M4 Developer",
            role="DEVELOPER",
        )
        self.tester = User.objects.create_user(
            email="m4.tester@example.org",
            password=TEST_PASSWORD,
            display_name="M4 Tester",
            role="TESTER",
        )

    def login_as(self, user):
        """Authenticate as the given user and set JWT Bearer token on client."""
        res = self.client.post(
            reverse("login"),
            {"email": user.email, "password": TEST_PASSWORD},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK, f"Login failed for {user.email}")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res.data

    def test_complete_end_to_end_collaborative_workflow(self):
        """
        Runs the full integration flow through the real REST API:
        1. PM creates a project.
        2. Tester creates a bug issue in the project.
        3. PM assigns the issue to Developer.
        4. Developer adds a comment.
        5. Tester uploads an attachment.
        6. PM creates a sprint and assigns the issue to it.
        7. PM starts the sprint.
        8. Developer moves Open -> In Progress -> Testing.
        9. Tester moves Testing -> Resolved.
        10. PM moves Resolved -> Closed.
        11. PM/Admin verify report summary and analytics include the issue.
        """
        # -------------------------------------------------------------------
        # Step 1: Create project (PM)
        # -------------------------------------------------------------------
        self.login_as(self.pm)
        proj_res = self.client.post(
            reverse("project-list-create"),
            {
                "project_name": "E-Commerce Core",
                "description": "Main retail checkout and payment services.",
                "created_date": "2026-11-28",
                "project_manager": self.pm.user_id,
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        self.assertEqual(proj_res.status_code, status.HTTP_201_CREATED)
        project_id = proj_res.data["project_id"]
        self.assertTrue(project_id.startswith("PRJ-"))

        # -------------------------------------------------------------------
        # Step 2: Create issue (Tester)
        # -------------------------------------------------------------------
        self.login_as(self.tester)
        issue_res = self.client.post(
            reverse("issue-list-create"),
            {
                "title": "Payment gateway timeout on checkout submit",
                "description": "Clicking Place Order times out after 30 seconds on production gateway.",
                "issue_type": "Bug",
                "severity": "High",
                "priority": "P2",
                "project": project_id,
                "module": "Checkout",
            },
            format="json",
        )
        self.assertEqual(issue_res.status_code, status.HTTP_201_CREATED, f"Issue create error: {issue_res.data}")
        self.assertEqual(issue_res.status_code, status.HTTP_201_CREATED, f"Issue create error: {issue_res.data}")
        issue_id = issue_res.data["issue_id"]
        self.assertTrue(issue_id.startswith("BUG-"))
        self.assertEqual(issue_res.data["status"], "Open")

        # -------------------------------------------------------------------
        # Step 3: Assign issue to Developer (PM)
        # -------------------------------------------------------------------
        self.login_as(self.pm)
        assign_res = self.client.post(
            reverse("issue-assign", args=[issue_id]),
            {"assigned_to": self.developer.user_id},
            format="json",
        )
        self.assertEqual(assign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(assign_res.data["assigned_to"], self.developer.user_id)

        # -------------------------------------------------------------------
        # Step 4: Add comment (Developer)
        # -------------------------------------------------------------------
        self.login_as(self.developer)
        comment_res = self.client.post(
            reverse("issue-comments", args=[issue_id]),
            {"body": "Identified connection pool exhaustion in payment client. Drafting fix."},
            format="json",
        )
        self.assertEqual(comment_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(comment_res.data["author_name"], self.developer.display_name)
        self.assertIn("connection pool", comment_res.data["body"])

        # -------------------------------------------------------------------
        # Step 5: Upload attachment (Tester)
        # -------------------------------------------------------------------
        self.login_as(self.tester)
        upload = SimpleUploadedFile("gateway_trace.png", VALID_PNG_BYTES, content_type="image/png")
        attach_res = self.client.post(
            reverse("issue-attachments", args=[issue_id]),
            {"file": upload, "description": "Network timeout stack trace"},
            format="multipart",
        )
        self.assertEqual(attach_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(attach_res.data["original_name"], "gateway_trace.png")

        # -------------------------------------------------------------------
        # Step 6: Create Sprint and assign issue to it (PM)
        # -------------------------------------------------------------------
        self.login_as(self.pm)
        sprint_res = self.client.post(
            reverse("sprint-list"),
            {
                "project": project_id,
                "sprint_name": "Checkout Stability Sprint",
                "goal": "Resolve payment gateway bottlenecks and timeouts",
                "start_date": "2026-12-01",
                "end_date": "2026-12-14",
            },
            format="json",
        )
        self.assertEqual(sprint_res.status_code, status.HTTP_201_CREATED)
        sprint_id = sprint_res.data["sprint_id"]

        add_issue_res = self.client.post(
            reverse("sprint-assign-issues", args=[sprint_id]),
            {"issue_ids": [issue_id]},
            format="json",
        )
        self.assertEqual(add_issue_res.status_code, status.HTTP_200_OK)

        # -------------------------------------------------------------------
        # Step 7: Start sprint (PM)
        # -------------------------------------------------------------------
        start_res = self.client.post(
            reverse("sprint-start", args=[sprint_id]),
            format="json",
        )
        self.assertEqual(start_res.status_code, status.HTTP_200_OK)
        self.assertEqual(start_res.data["status"], "ACTIVE")

        # -------------------------------------------------------------------
        # Step 8: Status Transitions
        # Open -> In Progress (Developer)
        # In Progress -> Testing (Developer)
        # Testing -> Resolved (Tester)
        # Resolved -> Closed (PM)
        # -------------------------------------------------------------------
        self.login_as(self.developer)
        status_res = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "In Progress"},
            format="json",
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["status"], "In Progress")

        status_res = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "Testing"},
            format="json",
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["status"], "Testing")

        self.login_as(self.tester)
        status_res = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "Resolved"},
            format="json",
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["status"], "Resolved")

        self.login_as(self.pm)
        status_res = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "Closed"},
            format="json",
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["status"], "Closed")

        # -------------------------------------------------------------------
        # Step 9: Reports & Analytics verification (PM & Admin)
        # -------------------------------------------------------------------
        # PM report scoped to their project
        report_res = self.client.get(
            f"{reverse('report-issue-summary')}?project={project_id}",
            format="json",
        )
        self.assertEqual(report_res.status_code, status.HTTP_200_OK)
        self.assertEqual(report_res.data["total"], 1)
        self.assertEqual(report_res.data["by_type"].get("Bug"), 1)
        self.assertEqual(report_res.data["by_status"].get("Closed"), 1)
        self.assertTrue(
            any(row["issue_id"] == issue_id for row in report_res.data["rows"]),
            f"Expected {issue_id} in report rows",
        )

        # Admin dashboard analytics check
        self.login_as(self.admin)
        analytics_res = self.client.get(
            f"{reverse('dashboard-analytics')}?project={project_id}",
            format="json",
        )
        self.assertEqual(analytics_res.status_code, status.HTTP_200_OK)
        self.assertEqual(analytics_res.data["total_issues"], 1)

    def test_negative_developer_cannot_create_project_403(self):
        """DEVELOPER role is forbidden from creating projects (403)."""
        self.login_as(self.developer)
        res = self.client.post(
            reverse("project-list-create"),
            {
                "project_name": "Forbidden Project",
                "description": "Developer should not be able to create this",
                "created_date": "2026-11-28",
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_negative_invalid_status_jump_rejected_400(self):
        """Invalid workflow jumps (e.g. Open directly to Resolved) are rejected with 400."""
        # Setup: PM creates a project, Tester reports an issue in Open status
        self.login_as(self.pm)
        proj_res = self.client.post(
            reverse("project-list-create"),
            {
                "project_name": "Workflow Jump Test",
                "created_date": "2026-11-28",
                "lifecycle_status": "ACTIVE",
            },
            format="json",
        )
        project_id = proj_res.data["project_id"]

        self.login_as(self.tester)
        issue_res = self.client.post(
            reverse("issue-list-create"),
            {
                "title": "Workflow jump bug",
                "description": "Test invalid transitions",
                "issue_type": "Bug",
                "severity": "Low",
                "priority": "P4",
                "project": project_id,
                "module": "Billing",
            },
            format="json",
        )
        self.assertEqual(issue_res.status_code, status.HTTP_201_CREATED, f"Issue create error: {issue_res.data}")
        issue_id = issue_res.data["issue_id"]
        self.assertEqual(issue_res.data["status"], "Open")

        # PM tries to jump directly from Open to Resolved (invalid jump)
        self.login_as(self.pm)
        res = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "Resolved"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid transition", res.data["detail"])

        # Try an unknown status name
        res_unknown = self.client.post(
            reverse("issue-status", args=[issue_id]),
            {"status": "UnknownStatusXYZ"},
            format="json",
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not a valid status", res_unknown.data["detail"])

    def test_negative_unauthenticated_requests_get_401(self):
        """Requests without authentication credentials receive 401 Unauthorized."""
        self.client.credentials()  # clear credentials

        # 1. Project create
        res = self.client.post(
            reverse("project-list-create"),
            {"project_name": "Unauth Project"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # 2. Issue create
        res = self.client.post(
            reverse("issue-list-create"),
            {"title": "Unauth Issue"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # 3. Status change
        res = self.client.post(
            reverse("issue-status", args=["BUG-99999"]),
            {"status": "In Progress"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # 4. Reports access
        res = self.client.get(
            reverse("report-issue-summary"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
