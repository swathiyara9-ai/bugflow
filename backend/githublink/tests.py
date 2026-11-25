"""
Tests for the githublink app (Milestone 3 Day 5 / Chunk M3.5).

Covers:
- GET  /api/github/repos/         (ADMIN all, PM managed, others their own, 401 unauth)
- POST /api/github/link/          (ADMIN/PM 201, DEVELOPER/TESTER 403, 401 unauth, invalid issue/repo 400, missing fields 400)
- GET  /api/issues/{id}/github/   (200 list, empty state, DEVELOPER scoping 404, cascade delete)
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from githublink.models import GitHubLink
from issues.models import Issue, WorkflowState
from projects.models import Project

User = get_user_model()
PW = "Sup3rSecret!Pass"


class GitHubLinkTestBase(APITestCase):
    """Shared test fixtures for GitHubLink tests."""

    @classmethod
    def setUpTestData(cls):
        # Workflow state
        cls.st_open = WorkflowState.objects.create(
            state_id="ST-01", state_name="Open", sequence=1, terminal=False
        )
        # Users
        cls.admin = User.objects.create_user(
            email="admin_gh@example.org",
            password=PW,
            display_name="Admin GH",
            role="ADMIN",
        )
        cls.pm = User.objects.create_user(
            email="pm_gh@example.org",
            password=PW,
            display_name="PM GH",
            role="PROJECT_MANAGER",
        )
        cls.other_pm = User.objects.create_user(
            email="otherpm_gh@example.org",
            password=PW,
            display_name="Other PM",
            role="PROJECT_MANAGER",
        )
        cls.dev = User.objects.create_user(
            email="dev_gh@example.org",
            password=PW,
            display_name="Dev GH",
            role="DEVELOPER",
        )
        cls.other_dev = User.objects.create_user(
            email="otherdev_gh@example.org",
            password=PW,
            display_name="Other Dev",
            role="DEVELOPER",
        )
        cls.tester = User.objects.create_user(
            email="tester_gh@example.org",
            password=PW,
            display_name="Tester GH",
            role="TESTER",
        )

        # Projects
        cls.project1 = Project.objects.create(
            project_id="PRJ-GH1",
            project_name="Online Shopping",
            description="Shop project",
            created_date=date(2024, 1, 1),
            project_manager=cls.pm,
            lifecycle_status="ACTIVE",
        )
        cls.project2 = Project.objects.create(
            project_id="PRJ-GH2",
            project_name="Hospital Management",
            description="Hospital project",
            created_date=date(2024, 1, 1),
            project_manager=cls.other_pm,
            lifecycle_status="ACTIVE",
        )

        # Issues
        cls.issue1 = Issue.objects.create(
            issue_id="BUG-GH01",
            title="Checkout button unresponsive",
            description="Button does nothing",
            issue_type="Bug",
            severity="High",
            priority="P1",
            status=cls.st_open,
            project=cls.project1,
            assigned_to=cls.dev,
            created_by=cls.tester,
            created_date=date.today(),
            updated_date=date.today(),
        )
        cls.issue2 = Issue.objects.create(
            issue_id="BUG-GH02",
            title="Billing calculation incorrect",
            description="Math error in tax",
            issue_type="Bug",
            severity="Medium",
            priority="P2",
            status=cls.st_open,
            project=cls.project2,
            assigned_to=cls.other_dev,
            created_by=cls.tester,
            created_date=date.today(),
            updated_date=date.today(),
        )

    def login(self, user):
        res = self.client.post(
            reverse("login"), {"email": user.email, "password": PW}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res


class GitHubReposEndpointTests(GitHubLinkTestBase):
    """Test GET /api/github/repos/ endpoint."""

    def test_admin_gets_all_repos(self):
        """ADMIN gets all connected repositories."""
        self.login(self.admin)
        res = self.client.get(reverse("github-repos"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsInstance(res.data, list)
        repo_names = [r["repo"] for r in res.data]
        self.assertIn("bugflow/online-shopping", repo_names)
        self.assertIn("bugflow/hospital-management", repo_names)

    def test_pm_gets_managed_repos_only(self):
        """PM only sees repos for projects they manage."""
        self.login(self.pm)
        res = self.client.get(reverse("github-repos"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        repo_names = [r["repo"] for r in res.data]
        self.assertIn("bugflow/online-shopping", repo_names)
        self.assertNotIn("bugflow/hospital-management", repo_names)

    def test_developer_gets_own_project_repos(self):
        """DEVELOPER gets repos for projects where they have assigned issues."""
        self.login(self.dev)
        res = self.client.get(reverse("github-repos"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        repo_names = [r["repo"] for r in res.data]
        self.assertIn("bugflow/online-shopping", repo_names)
        self.assertNotIn("bugflow/hospital-management", repo_names)

    def test_unauthenticated_repos_401(self):
        """Unauthenticated request returns 401."""
        res = self.client.get(reverse("github-repos"), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class GitHubLinkEndpointTests(GitHubLinkTestBase):
    """Test POST /api/github/link/ endpoint."""

    def test_admin_link_commit_success(self):
        """ADMIN can link an issue to a commit (201 Created)."""
        self.login(self.admin)
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "a1b2c3d",
            "commit_message": "Fix checkout crash on click",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["issue_id"], self.issue1.issue_id)
        self.assertEqual(res.data["repo"], "bugflow/online-shopping")
        self.assertEqual(res.data["commit_sha"], "a1b2c3d")
        self.assertEqual(res.data["commit_message"], "Fix checkout crash on click")
        self.assertEqual(
            res.data["commit_url"],
            "https://github.com/bugflow/online-shopping/commit/a1b2c3d",
        )
        self.assertEqual(res.data["linked_by"], self.admin.user_id)
        self.assertEqual(res.data["linked_by_name"], self.admin.display_name)

    def test_pm_link_commit_managed_project_success(self):
        """PM can link an issue to a commit for a project they manage."""
        self.login(self.pm)
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "f9e8d7c",
            "commit_message": "PM commit link test",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["linked_by"], self.pm.user_id)

    def test_pm_link_commit_unmanaged_project_400(self):
        """PM cannot link a commit to an issue in an unmanaged project."""
        self.login(self.pm)
        payload = {
            "issue_id": self.issue2.issue_id,  # project2 is managed by other_pm
            "repo": "bugflow/hospital-management",
            "commit_sha": "1234567",
            "commit_message": "Illegal PM link",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("repo", res.data)

    def test_developer_link_commit_403(self):
        """DEVELOPER cannot link a commit (403 Forbidden)."""
        self.login(self.dev)
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "a1b2c3d",
            "commit_message": "Dev trying to link",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_link_commit_403(self):
        """TESTER cannot link a commit (403 Forbidden)."""
        self.login(self.tester)
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "a1b2c3d",
            "commit_message": "Tester trying to link",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_link_commit_401(self):
        """Unauthenticated request returns 401."""
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "a1b2c3d",
            "commit_message": "Anon trying to link",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_link_commit_invalid_issue_400(self):
        """Invalid issue_id returns 400 Bad Request."""
        self.login(self.admin)
        payload = {
            "issue_id": "BUG-NONEXISTENT",
            "repo": "bugflow/online-shopping",
            "commit_sha": "a1b2c3d",
            "commit_message": "Commit on fake issue",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("issue_id", res.data)

    def test_link_commit_invalid_repo_400(self):
        """Unconnected repository returns 400 Bad Request."""
        self.login(self.admin)
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "random-org/unconnected-repo",
            "commit_sha": "a1b2c3d",
            "commit_message": "Commit on unconnected repo",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("repo", res.data)

    def test_link_commit_missing_fields_400(self):
        """Missing required fields return 400 Bad Request."""
        self.login(self.admin)
        # Missing commit_sha and commit_message
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_link_commit_explicit_commit_url(self):
        """If commit_url is provided, it is stored as specified."""
        self.login(self.admin)
        custom_url = "https://github.com/custom/repo/commit/1234567890abcdef"
        payload = {
            "issue_id": self.issue1.issue_id,
            "repo": "bugflow/online-shopping",
            "commit_sha": "1234567",
            "commit_message": "Custom url commit",
            "commit_url": custom_url,
        }
        res = self.client.post(reverse("github-link"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["commit_url"], custom_url)


class IssueGitHubRefsEndpointTests(GitHubLinkTestBase):
    """Test GET /api/issues/{id}/github/ endpoint."""

    def test_get_refs_empty(self):
        """Issue with no linked commits returns empty list."""
        self.login(self.admin)
        res = self.client.get(
            reverse("issue-github-refs", kwargs={"issue_id": self.issue1.issue_id}),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, [])

    def test_get_refs_multiple_newest_first(self):
        """Multiple linked commits are returned ordered newest first."""
        GitHubLink.objects.create(
            issue=self.issue1,
            repo="bugflow/online-shopping",
            commit_sha="1111111",
            commit_url="https://github.com/bugflow/online-shopping/commit/1111111",
            commit_message="Initial commit",
            linked_by=self.admin,
        )
        GitHubLink.objects.create(
            issue=self.issue1,
            repo="bugflow/online-shopping",
            commit_sha="2222222",
            commit_url="https://github.com/bugflow/online-shopping/commit/2222222",
            commit_message="Follow-up fix",
            linked_by=self.pm,
        )

        self.login(self.admin)
        res = self.client.get(
            reverse("issue-github-refs", kwargs={"issue_id": self.issue1.issue_id}),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)
        # Newest first
        self.assertEqual(res.data[0]["commit_sha"], "2222222")
        self.assertEqual(res.data[1]["commit_sha"], "1111111")

    def test_developer_get_refs_assigned_issue_200(self):
        """DEVELOPER can view refs on an issue assigned to them."""
        GitHubLink.objects.create(
            issue=self.issue1,
            repo="bugflow/online-shopping",
            commit_sha="abc1234",
            commit_url="https://github.com/bugflow/online-shopping/commit/abc1234",
            commit_message="Assigned dev commit",
            linked_by=self.admin,
        )
        self.login(self.dev)
        res = self.client.get(
            reverse("issue-github-refs", kwargs={"issue_id": self.issue1.issue_id}),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_developer_get_refs_unassigned_issue_404(self):
        """DEVELOPER cannot view refs on an issue not assigned to them (404 Not Found)."""
        self.login(self.dev)
        res = self.client.get(
            reverse("issue-github-refs", kwargs={"issue_id": self.issue2.issue_id}),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_get_refs_401(self):
        """Unauthenticated call to issue refs returns 401."""
        res = self.client.get(
            reverse("issue-github-refs", kwargs={"issue_id": self.issue1.issue_id}),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cascade_delete_issue_removes_links(self):
        """Deleting an issue cascades to its GitHubLink records."""
        link = GitHubLink.objects.create(
            issue=self.issue1,
            repo="bugflow/online-shopping",
            commit_sha="cascade1",
            commit_url="https://github.com/bugflow/online-shopping/commit/cascade1",
            commit_message="Will cascade",
            linked_by=self.admin,
        )
        link_id = link.id
        self.assertTrue(GitHubLink.objects.filter(id=link_id).exists())

        self.issue1.delete()
        self.assertFalse(GitHubLink.objects.filter(id=link_id).exists())
