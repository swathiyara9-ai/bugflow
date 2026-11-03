"""
Test fixtures and helpers for sprint tests.
"""

from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from issues.models import Issue, WorkflowState
from projects.models import Project

User = get_user_model()


class SprintTestCase(APITestCase):
    """Base test case providing shared users, projects, workflow states, and issues."""

    @classmethod
    def setUpTestData(cls):
        # 1. Workflow states
        cls.ws_open, _ = WorkflowState.objects.get_or_create(
            state_id="ST-01",
            defaults={"state_name": "Open", "sequence": 1, "terminal": False},
        )
        cls.ws_inp, _ = WorkflowState.objects.get_or_create(
            state_id="ST-02",
            defaults={"state_name": "In Progress", "sequence": 2, "terminal": False},
        )
        cls.ws_test, _ = WorkflowState.objects.get_or_create(
            state_id="ST-03",
            defaults={"state_name": "Testing", "sequence": 3, "terminal": False},
        )
        cls.ws_res, _ = WorkflowState.objects.get_or_create(
            state_id="ST-04",
            defaults={"state_name": "Resolved", "sequence": 4, "terminal": True},
        )
        cls.ws_cls, _ = WorkflowState.objects.get_or_create(
            state_id="ST-05",
            defaults={"state_name": "Closed", "sequence": 5, "terminal": True},
        )

        # 2. Users
        cls.admin = User.objects.create_user(
            email="sprint_admin@example.org",
            password="password123",
            display_name="Sprint Admin",
            role="ADMIN",
        )
        cls.pm1 = User.objects.create_user(
            email="sprint_pm1@example.org",
            password="password123",
            display_name="Sprint PM1",
            role="PROJECT_MANAGER",
        )
        cls.pm2 = User.objects.create_user(
            email="sprint_pm2@example.org",
            password="password123",
            display_name="Sprint PM2",
            role="PROJECT_MANAGER",
        )
        cls.developer = User.objects.create_user(
            email="sprint_dev@example.org",
            password="password123",
            display_name="Sprint Dev",
            role="DEVELOPER",
        )
        cls.other_dev = User.objects.create_user(
            email="sprint_dev2@example.org",
            password="password123",
            display_name="Sprint Dev 2",
            role="DEVELOPER",
        )
        cls.tester = User.objects.create_user(
            email="sprint_tester@example.org",
            password="password123",
            display_name="Sprint Tester",
            role="TESTER",
        )

        # 3. Projects
        cls.project1 = Project.objects.create(
            project_id="PRJ-001",
            project_name="Alpha Project",
            description="First test project",
            created_date=date(2025, 1, 1),
            project_manager=cls.pm1,
            lifecycle_status="ACTIVE",
        )
        cls.project2 = Project.objects.create(
            project_id="PRJ-002",
            project_name="Beta Project",
            description="Second test project",
            created_date=date(2025, 1, 1),
            project_manager=cls.pm2,
            lifecycle_status="ACTIVE",
        )

        # 4. Issues for Project 1
        cls.issue1 = Issue.objects.create(
            issue_id="BUG-90001",
            title="Alpha issue 1 (Open)",
            description="Description 1",
            issue_type="Bug",
            severity="High",
            priority="P1",
            status=cls.ws_open,
            project=cls.project1,
            created_by=cls.tester,
            assigned_to=cls.developer,
            component="Auth",
        )
        cls.issue2 = Issue.objects.create(
            issue_id="BUG-90002",
            title="Alpha issue 2 (In Progress)",
            description="Description 2",
            issue_type="Bug",
            severity="Medium",
            priority="P2",
            status=cls.ws_inp,
            project=cls.project1,
            created_by=cls.tester,
            assigned_to=cls.developer,
            component="Billing",
        )
        cls.issue3 = Issue.objects.create(
            issue_id="BUG-90003",
            title="Alpha issue 3 (Testing)",
            description="Description 3",
            issue_type="Feature Request",
            severity="Low",
            priority="P3",
            status=cls.ws_test,
            project=cls.project1,
            created_by=cls.tester,
            assigned_to=cls.other_dev,
            component="UI",
        )
        cls.issue_resolved = Issue.objects.create(
            issue_id="BUG-90004",
            title="Alpha issue 4 (Resolved)",
            description="Description 4",
            issue_type="Bug",
            severity="Critical",
            priority="P1",
            status=cls.ws_res,
            project=cls.project1,
            created_by=cls.tester,
            assigned_to=cls.developer,
            component="Auth",
        )
        cls.issue_closed = Issue.objects.create(
            issue_id="BUG-90005",
            title="Alpha issue 5 (Closed)",
            description="Description 5",
            issue_type="Enhancement",
            severity="Low",
            priority="P4",
            status=cls.ws_cls,
            project=cls.project1,
            created_by=cls.tester,
            component="Docs",
        )

        # 5. Issue for Project 2 (Cross-project testing)
        cls.issue_p2 = Issue.objects.create(
            issue_id="BUG-90006",
            title="Beta issue 1",
            description="Beta issue",
            issue_type="Bug",
            severity="Low",
            priority="P4",
            status=cls.ws_open,
            project=cls.project2,
            created_by=cls.tester,
            component="Core",
        )

    def auth(self, user):
        """Authenticate APIClient as user."""
        self.client.force_authenticate(user=user)

