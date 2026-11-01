"""
Shared helpers and base fixture for collaboration app tests.

File uploads use a temporary MEDIA_ROOT (never the real backend/media/), so
no test ever touches the real media folder.
"""

import shutil
import tempfile

from django.test import override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient

from issues.models import Issue, WorkflowState
from projects.models import Project

User = get_user_model()

PW = "Sup3rSecret!Pass"  # same password as issues/tests.py fixtures


def make_user(email, role, is_active=True, display_name=None):
    """Create a user with the standard test password."""
    return User.objects.create_user(
        email=email,
        password=PW,
        display_name=display_name or email.split("@")[0].title(),
        role=role,
        is_active=is_active,
    )


def authenticate(client, user):
    """Log ``user`` in via /api/auth/login/ and attach the JWT to ``client``."""
    res = client.post(
        reverse("login"),
        {"email": user.email, "password": PW},
        format="json",
    )
    assert res.status_code == 200, f"login failed: {res.data}"
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return res


# Small valid byte samples for upload tests.
VALID_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
VALID_JPG = b"\xff\xd8\xff" + b"\x00" * 40
VALID_PDF = b"%PDF-" + b"\x00" * 40
VALID_TXT = b"Hello, this is a plain text file.\n"
VALID_LOG = b"[2024-01-01 00:00:00] application started\n"


def upload_file(name, content, content_type="application/octet-stream"):
    """Build a ``SimpleUploadedFile`` for multipart POST tests."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile(name, content, content_type=content_type)


class CollabFixture(APITestCase):
    """Base fixture: users per role, one project, one open issue.

    Each subclass gets its own temporary MEDIA_ROOT (set up in setUpClass,
    removed in tearDownClass), so uploads never touch the real backend/media/
    folder and never collide with files from other test classes.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_dir = tempfile.mkdtemp(prefix="bugflow_collab_")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir)
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_dir, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        # Workflow states
        cls.st_open = WorkflowState.objects.create(
            state_id="ST-01", state_name="Open", sequence=1, terminal=False
        )
        cls.st_prog = WorkflowState.objects.create(
            state_id="ST-02", state_name="In Progress", sequence=2, terminal=False
        )
        cls.st_test = WorkflowState.objects.create(
            state_id="ST-03", state_name="Testing", sequence=3, terminal=False
        )
        cls.st_res = WorkflowState.objects.create(
            state_id="ST-04", state_name="Resolved", sequence=4, terminal=True
        )
        cls.st_closed = WorkflowState.objects.create(
            state_id="ST-05", state_name="Closed", sequence=5, terminal=True
        )
        # Project
        cls.project = Project.objects.create(
            project_id="PRJ-001",
            project_name="Online Shopping",
            description="desc",
            created_date=timezone.now().date(),
            lifecycle_status="ACTIVE",
        )
        # Users per role (PM == PROJECT_MANAGER)
        cls.admin = make_user("admin@example.org", "ADMIN", display_name="Admin One")
        cls.pm = make_user(
            "pm@example.org", "PROJECT_MANAGER", display_name="Pm One"
        )
        cls.dev_assigned = make_user(
            "dev_assigned@example.org", "DEVELOPER", display_name="Dev Assigned"
        )
        cls.dev_unassigned = make_user(
            "dev_unassigned@example.org", "DEVELOPER", display_name="Dev Unassigned"
        )
        cls.tester = make_user(
            "tester@example.org", "TESTER", display_name="Tester One"
        )
        # Open issue, assigned to dev_assigned, created by tester
        cls.issue = Issue.objects.create(
            issue_id="BUG-90001",
            title="Existing issue",
            description="desc",
            issue_type="Bug",
            severity="Low",
            priority="P3",
            status=cls.st_open,
            project=cls.project,
            assigned_to=cls.dev_assigned,
            created_by=cls.tester,
            created_date=timezone.now().date(),
            updated_date=timezone.now().date(),
            component="Checkout",
        )

    def login(self, user):
        authenticate(self.client, user)
        return self.client

    def auth_client(self, user):
        """Return a fresh authenticated APIClient for ``user``."""
        client = APIClient()
        authenticate(client, user)
        return client
