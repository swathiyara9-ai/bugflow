"""
Milestone 4, Day 3: Role-Based Access Control (RBAC) & Privilege Escalation tests
for projects, users/profile, sprints (detail, lifecycle, board), and backlog.

Expected status codes follow docs/prd.md, docs/architecture.md, docs/rules.md,
docs/milestone2/architecture.md, docs/milestone2/rules.md, and docs/milestone2/test-cases.md.
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from issues.models import Issue, WorkflowState
from projects.models import Project
from sprints.models import Sprint

User = get_user_model()
STRONG_PASSWORD = "Sup3rSecret!Pass"


class ProjectsUsersSprintsRBACTests(APITestCase):
    """Data-driven RBAC and privilege-escalation tests for projects, users, sprints, and backlog."""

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
        self.pm1 = self._make_user("USR-002", "pm1@example.org", "PROJECT_MANAGER")
        self.pm2 = self._make_user("USR-003", "pm2@example.org", "PROJECT_MANAGER")
        self.dev = self._make_user("USR-004", "dev@example.org", "DEVELOPER")
        self.other_dev = self._make_user("USR-005", "other.dev@example.org", "DEVELOPER")
        self.tester = self._make_user("USR-006", "tester@example.org", "TESTER")

        self.project1 = Project.objects.create(
            project_id="PRJ-001",
            project_name="Alpha Project",
            created_date=date(2026, 1, 1),
            project_manager=self.pm1,
            lifecycle_status="ACTIVE",
        )
        self.project2 = Project.objects.create(
            project_id="PRJ-002",
            project_name="Beta Project",
            created_date=date(2026, 1, 1),
            project_manager=self.pm2,
            lifecycle_status="ACTIVE",
        )

        self.sprint1 = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint Alpha 1",
            goal="Alpha goal",
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 14),
            status=Sprint.Status.PLANNED,
            created_by=self.pm1,
        )
        self.sprint2 = Sprint.objects.create(
            sprint_id="SP-02-01",
            project=self.project2,
            sprint_name="Sprint Beta 1",
            goal="Beta goal",
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 14),
            status=Sprint.Status.PLANNED,
            created_by=self.pm2,
        )

        # Issues in project1 (backlog and sprint1) and project2 (backlog)
        self.issue1 = self._make_issue("BUG-00001", self.project1, self.pm1, self.dev, sprint=None)
        self.issue1_other = self._make_issue(
            "BUG-00002", self.project1, self.pm1, self.other_dev, sprint=self.sprint1
        )
        self.issue1_assigned_sprint = self._make_issue(
            "BUG-00003", self.project1, self.pm1, self.dev, sprint=self.sprint1
        )
        self.issue2 = self._make_issue("BUG-00004", self.project2, self.pm2, self.dev, sprint=None)

        self.tokens = {
            "ADMIN": self._login(self.admin.email),
            "PM1": self._login(self.pm1.email),
            "PM2": self._login(self.pm2.email),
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

    def _make_issue(self, issue_id, project, created_by, assigned_to, sprint=None):
        return Issue.objects.create(
            issue_id=issue_id,
            title=f"Issue {issue_id}",
            description="Sample description",
            issue_type="Bug",
            severity="High",
            priority="P1",
            status=self.states["Open"],
            project=project,
            created_by=created_by,
            assigned_to=assigned_to,
            sprint=sprint,
            component="Core",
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

    def _request(self, role, method, url, data=None):
        token = self.tokens[role]
        if token:
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        else:
            self.client.credentials()
        payload = data() if callable(data) else data
        fn = getattr(self.client, method.lower())
        if method.upper() in ("GET", "DELETE") and payload is None:
            return fn(url)
        return fn(url, payload, format="json")

    def _assert_matrix(self, cases):
        for role, method, url, payload, expected in cases:
            with self.subTest(role=role, method=method, url=url, expected=expected):
                res = self._request(role, method, url, data=payload)
                self.assertEqual(
                    res.status_code,
                    expected,
                    f"{role} {method} {url}: expected {expected}, got {res.status_code} ({getattr(res, 'data', '')})",
                )

    def test_projects_rbac(self):
        """
        Projects list, retrieve, create, update, and delete per role.
        - Read: all logged-in roles 200, ANON 401.
        - Create: ADMIN/PM 201, DEVELOPER/TESTER 403, ANON 401.
        - Update: ADMIN 200, own PM 200, PM of another project 403, DEVELOPER/TESTER 403, ANON 401.
        - Delete: no DELETE on projects in architecture.md §6 -> 405 for authenticated, 401 for ANON.
        """
        list_url = reverse("project-list-create")
        p1_url = reverse("project-detail", args=[self.project1.project_id])

        seq = {"n": 0}

        def make_project_payload():
            seq["n"] += 1
            return {
                "project_name": f"New Project {seq['n']}",
                "description": "Created by RBAC test",
                "created_date": "2026-01-10",
                "project_manager": self.pm1.user_id,
                "lifecycle_status": "ACTIVE",
            }

        cases = [
            # List projects
            ("ADMIN", "GET", list_url, None, 200),
            ("PM1", "GET", list_url, None, 200),
            ("DEVELOPER", "GET", list_url, None, 200),
            ("TESTER", "GET", list_url, None, 200),
            ("ANON", "GET", list_url, None, 401),
            # Retrieve project1
            ("ADMIN", "GET", p1_url, None, 200),
            ("PM1", "GET", p1_url, None, 200),
            ("PM2", "GET", p1_url, None, 200),
            ("DEVELOPER", "GET", p1_url, None, 200),
            ("TESTER", "GET", p1_url, None, 200),
            ("ANON", "GET", p1_url, None, 401),
            # Create project
            ("ADMIN", "POST", list_url, make_project_payload, 201),
            ("PM1", "POST", list_url, make_project_payload, 201),
            ("DEVELOPER", "POST", list_url, make_project_payload, 403),
            ("TESTER", "POST", list_url, make_project_payload, 403),
            ("ANON", "POST", list_url, make_project_payload, 401),
            # Update project1 (managed by PM1)
            ("ADMIN", "PATCH", p1_url, {"description": "Admin edit"}, 200),
            ("PM1", "PATCH", p1_url, {"description": "Own PM edit"}, 200),
            ("PM2", "PATCH", p1_url, {"description": "Other PM edit"}, 403),
            ("DEVELOPER", "PATCH", p1_url, {"description": "Dev edit"}, 403),
            ("TESTER", "PATCH", p1_url, {"description": "Tester edit"}, 403),
            ("ANON", "PATCH", p1_url, {"description": "Anon edit"}, 401),
            # Delete project1 (not implemented in architecture.md §6 -> 405; ANON -> 401)
            ("ADMIN", "DELETE", p1_url, None, 405),
            ("PM1", "DELETE", p1_url, None, 405),
            ("PM2", "DELETE", p1_url, None, 405),
            ("DEVELOPER", "DELETE", p1_url, None, 405),
            ("TESTER", "DELETE", p1_url, None, 405),
            ("ANON", "DELETE", p1_url, None, 401),
        ]
        self._assert_matrix(cases)

    def test_users_rbac(self):
        """
        Users list, retrieve, create, update, and delete/deactivate per role.
        Only ADMIN manages users; PM may only list ?role=DEVELOPER.
        """
        users_url = reverse("user-list-create")
        pm_dev_list_url = f"{users_url}?role=DEVELOPER"
        dev_detail_url = reverse("user-detail", args=[self.dev.user_id])
        tester_detail_url = reverse("user-detail", args=[self.tester.user_id])

        disposable_no_issues = self._make_user("USR-050", "disposable@example.org", "TESTER")
        disposable_with_issues = self._make_user("USR-051", "hasissues@example.org", "DEVELOPER")
        self._make_issue("BUG-00050", self.project1, self.pm1, disposable_with_issues)

        seq = {"n": 0}

        def make_user_payload():
            seq["n"] += 1
            return {
                "display_name": f"Created User {seq['n']}",
                "email": f"created{seq['n']}@example.org",
                "role": "DEVELOPER",
                "password": STRONG_PASSWORD,
                "is_active": True,
            }

        cases = [
            # List users: ADMIN 200, PM without ?role=DEVELOPER 403, PM with ?role=DEVELOPER 200
            ("ADMIN", "GET", users_url, None, 200),
            ("PM1", "GET", users_url, None, 403),
            ("PM1", "GET", pm_dev_list_url, None, 200),
            ("DEVELOPER", "GET", users_url, None, 403),
            ("TESTER", "GET", users_url, None, 403),
            ("ANON", "GET", users_url, None, 401),
            # Retrieve user detail: ADMIN 200, others 403 (even on self), ANON 401
            ("ADMIN", "GET", dev_detail_url, None, 200),
            ("PM1", "GET", dev_detail_url, None, 403),
            ("DEVELOPER", "GET", dev_detail_url, None, 403),
            ("TESTER", "GET", tester_detail_url, None, 403),
            ("ANON", "GET", dev_detail_url, None, 401),
            # Create user: ADMIN 201, others 403, ANON 401
            ("ADMIN", "POST", users_url, make_user_payload, 201),
            ("PM1", "POST", users_url, make_user_payload, 403),
            ("DEVELOPER", "POST", users_url, make_user_payload, 403),
            ("TESTER", "POST", users_url, make_user_payload, 403),
            ("ANON", "POST", users_url, make_user_payload, 401),
            # Update user: ADMIN 200, PM/DEV/TESTER 403, ANON 401
            ("ADMIN", "PATCH", tester_detail_url, {"display_name": "Admin Renamed"}, 200),
            ("PM1", "PATCH", tester_detail_url, {"display_name": "PM Rename"}, 403),
            ("DEVELOPER", "PATCH", dev_detail_url, {"role": "ADMIN"}, 403),
            ("TESTER", "PATCH", tester_detail_url, {"role": "ADMIN"}, 403),
            ("ANON", "PATCH", dev_detail_url, {"role": "ADMIN"}, 401),
            # Delete / deactivate user: non-ADMIN 403, ANON 401
            ("PM1", "DELETE", tester_detail_url, None, 403),
            ("DEVELOPER", "DELETE", tester_detail_url, None, 403),
            ("TESTER", "DELETE", tester_detail_url, None, 403),
            ("ANON", "DELETE", tester_detail_url, None, 401),
            # ADMIN delete user without issues -> 204; user with issues -> 200 deactivated
            ("ADMIN", "DELETE", reverse("user-detail", args=[disposable_no_issues.user_id]), None, 204),
            ("ADMIN", "DELETE", reverse("user-detail", args=[disposable_with_issues.user_id]), None, 200),
        ]
        self._assert_matrix(cases)

        disposable_with_issues.refresh_from_db()
        self.assertFalse(disposable_with_issues.is_active)

    def test_privilege_escalation_blocked(self):
        """
        DEVELOPER and TESTER must not be able to change their own role, is_staff,
        or is_superuser via /api/users/{id}/, /api/auth/me/, or /api/auth/register/.
        """
        me_url = reverse("me")
        for role_key, user_obj in [("DEVELOPER", self.dev), ("TESTER", self.tester)]:
            orig_role = user_obj.role
            user_url = reverse("user-detail", args=[user_obj.user_id])

            # 1. Attempting to escalate via /api/users/{self}/ -> 403
            res_user = self._request(
                role_key,
                "PATCH",
                user_url,
                {"role": "ADMIN", "is_staff": True, "is_superuser": True},
            )
            self.assertEqual(res_user.status_code, 403)

            # 2. Attempting to change role via PATCH /api/auth/me/ -> 400
            res_role = self._request(
                role_key,
                "PATCH",
                me_url,
                {"display_name": "Escalator", "role": "ADMIN"},
            )
            self.assertEqual(res_role.status_code, 400)

            # 3. Attempting to set is_staff / is_superuser via PATCH /api/auth/me/
            res_staff_only = self._request(role_key, "PATCH", me_url, {"is_staff": True})
            self.assertEqual(res_staff_only.status_code, 400)

            res_staff_with_name = self._request(
                role_key,
                "PATCH",
                me_url,
                {"display_name": "Valid Name", "is_staff": True, "is_superuser": True},
            )
            self.assertIn(res_staff_with_name.status_code, (200, 400))

            user_obj.refresh_from_db()
            self.assertEqual(user_obj.role, orig_role)
            self.assertFalse(user_obj.is_staff)
            self.assertFalse(user_obj.is_superuser)

        # 4. Self-registration cannot set role, is_staff, or is_superuser
        self.client.credentials()
        reg_res = self.client.post(
            reverse("register"),
            {
                "display_name": "Attacker",
                "email": "attacker@example.org",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
                "role": "ADMIN",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, 201)
        created = User.objects.get(email="attacker@example.org")
        self.assertEqual(created.role, "TESTER")
        self.assertFalse(created.is_staff)
        self.assertFalse(created.is_superuser)

    def test_sprints_rbac(self):
        """
        Sprints list, detail, create, update, delete, start, complete, assign/remove issues,
        and sprint board across ADMIN, managing PM (PM1), other PM (PM2), DEVELOPER, TESTER, ANON.
        """
        sprints_url = reverse("sprint-list")
        s1_detail = reverse("sprint-detail", args=[self.sprint1.sprint_id])
        s1_board = reverse("sprint-board", args=[self.sprint1.sprint_id])
        s1_start = reverse("sprint-start", args=[self.sprint1.sprint_id])
        s1_complete = reverse("sprint-complete", args=[self.sprint1.sprint_id])
        s1_assign = reverse("sprint-assign-issues", args=[self.sprint1.sprint_id])
        s1_remove = reverse("sprint-remove-issues", args=[self.sprint1.sprint_id])

        # Extra planned empty sprint on project1 for delete tests
        empty_sprint_p1 = Sprint.objects.create(
            sprint_id="SP-01-02",
            project=self.project1,
            sprint_name="Empty Planned P1",
            start_date=date(2026, 3, 1),
            end_date=date(2026, 3, 14),
            status=Sprint.Status.PLANNED,
            created_by=self.pm1,
        )
        empty_sprint_admin = Sprint.objects.create(
            sprint_id="SP-01-03",
            project=self.project1,
            sprint_name="Empty Planned Admin",
            start_date=date(2026, 4, 1),
            end_date=date(2026, 4, 14),
            status=Sprint.Status.PLANNED,
            created_by=self.admin,
        )
        # Extra planned sprint on project2 for ADMIN start/complete checks
        s2_start = reverse("sprint-start", args=[self.sprint2.sprint_id])
        s2_complete = reverse("sprint-complete", args=[self.sprint2.sprint_id])

        seq = {"n": 0}

        def make_sprint_payload():
            seq["n"] += 1
            return {
                "project": self.project1.project_id,
                "sprint_name": f"Created Sprint {seq['n']}",
                "goal": "RBAC sprint",
                "start_date": "2026-05-01",
                "end_date": "2026-05-14",
            }

        cases = [
            # List sprints: all 4 roles 200, ANON 401
            ("ADMIN", "GET", sprints_url, None, 200),
            ("PM1", "GET", sprints_url, None, 200),
            ("PM2", "GET", sprints_url, None, 200),
            ("DEVELOPER", "GET", sprints_url, None, 200),
            ("TESTER", "GET", sprints_url, None, 200),
            ("ANON", "GET", sprints_url, None, 401),
            # Sprint detail: all 4 roles 200, ANON 401
            ("ADMIN", "GET", s1_detail, None, 200),
            ("PM1", "GET", s1_detail, None, 200),
            ("PM2", "GET", s1_detail, None, 200),
            ("DEVELOPER", "GET", s1_detail, None, 200),
            ("TESTER", "GET", s1_detail, None, 200),
            ("ANON", "GET", s1_detail, None, 401),
            # Sprint board: all 4 roles 200, ANON 401
            ("ADMIN", "GET", s1_board, None, 200),
            ("PM1", "GET", s1_board, None, 200),
            ("PM2", "GET", s1_board, None, 200),
            ("DEVELOPER", "GET", s1_board, None, 200),
            ("TESTER", "GET", s1_board, None, 200),
            ("ANON", "GET", s1_board, None, 401),
            # Create sprint on project1: ADMIN/PM1 201, PM2/DEV/TESTER 403, ANON 401
            ("ADMIN", "POST", sprints_url, make_sprint_payload, 201),
            ("PM1", "POST", sprints_url, make_sprint_payload, 201),
            ("PM2", "POST", sprints_url, make_sprint_payload, 403),
            ("DEVELOPER", "POST", sprints_url, make_sprint_payload, 403),
            ("TESTER", "POST", sprints_url, make_sprint_payload, 403),
            ("ANON", "POST", sprints_url, make_sprint_payload, 401),
            # Update sprint1: ADMIN/PM1 200, PM2/DEV/TESTER 403, ANON 401
            ("ADMIN", "PATCH", s1_detail, {"goal": "Admin goal"}, 200),
            ("PM1", "PATCH", s1_detail, {"goal": "PM1 goal"}, 200),
            ("PM2", "PATCH", s1_detail, {"goal": "PM2 goal"}, 403),
            ("DEVELOPER", "PATCH", s1_detail, {"goal": "Dev goal"}, 403),
            ("TESTER", "PATCH", s1_detail, {"goal": "Tester goal"}, 403),
            ("ANON", "PATCH", s1_detail, {"goal": "Anon goal"}, 401),
            # Assign issues to sprint1: PM2/DEV/TESTER 403, ANON 401, PM1/ADMIN 200
            ("PM2", "POST", s1_assign, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("DEVELOPER", "POST", s1_assign, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("TESTER", "POST", s1_assign, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("ANON", "POST", s1_assign, {"issue_ids": [self.issue1.issue_id]}, 401),
            ("PM1", "POST", s1_assign, {"issue_ids": [self.issue1.issue_id]}, 200),
            # Remove issues from sprint1: PM2/DEV/TESTER 403, ANON 401, ADMIN 200
            ("PM2", "POST", s1_remove, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("DEVELOPER", "POST", s1_remove, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("TESTER", "POST", s1_remove, {"issue_ids": [self.issue1.issue_id]}, 403),
            ("ANON", "POST", s1_remove, {"issue_ids": [self.issue1.issue_id]}, 401),
            ("ADMIN", "POST", s1_remove, {"issue_ids": [self.issue1.issue_id]}, 200),
            # Start sprint1: PM2/DEV/TESTER 403, ANON 401, PM1 200, ADMIN on sprint2 200
            ("PM2", "POST", s1_start, {}, 403),
            ("DEVELOPER", "POST", s1_start, {}, 403),
            ("TESTER", "POST", s1_start, {}, 403),
            ("ANON", "POST", s1_start, {}, 401),
            ("PM1", "POST", s1_start, {}, 200),
            ("ADMIN", "POST", s2_start, {}, 200),
            # Complete sprint1: PM2/DEV/TESTER 403, ANON 401, PM1 200, ADMIN on sprint2 200
            ("PM2", "POST", s1_complete, {}, 403),
            ("DEVELOPER", "POST", s1_complete, {}, 403),
            ("TESTER", "POST", s1_complete, {}, 403),
            ("ANON", "POST", s1_complete, {}, 401),
            ("PM1", "POST", s1_complete, {}, 200),
            ("ADMIN", "POST", s2_complete, {}, 200),
            # Delete empty planned sprint: PM2/DEV/TESTER 403, ANON 401, PM1/ADMIN 204
            ("PM2", "DELETE", reverse("sprint-detail", args=[empty_sprint_p1.sprint_id]), None, 403),
            ("DEVELOPER", "DELETE", reverse("sprint-detail", args=[empty_sprint_p1.sprint_id]), None, 403),
            ("TESTER", "DELETE", reverse("sprint-detail", args=[empty_sprint_p1.sprint_id]), None, 403),
            ("ANON", "DELETE", reverse("sprint-detail", args=[empty_sprint_p1.sprint_id]), None, 401),
            ("PM1", "DELETE", reverse("sprint-detail", args=[empty_sprint_p1.sprint_id]), None, 204),
            ("ADMIN", "DELETE", reverse("sprint-detail", args=[empty_sprint_admin.sprint_id]), None, 204),
        ]
        self._assert_matrix(cases)

        # Verify DEVELOPER board scoping on sprint with assigned and unassigned issues
        sprint_board_check = Sprint.objects.create(
            sprint_id="SP-01-99",
            project=self.project1,
            sprint_name="Scope Check Sprint",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 6, 14),
            status=Sprint.Status.ACTIVE,
            created_by=self.pm1,
        )
        i_dev = self._make_issue("BUG-00091", self.project1, self.pm1, self.dev, sprint=sprint_board_check)
        i_other = self._make_issue("BUG-00092", self.project1, self.pm1, self.other_dev, sprint=sprint_board_check)

        dev_board = self._request("DEVELOPER", "GET", reverse("sprint-board", args=[sprint_board_check.sprint_id]))
        self.assertEqual(dev_board.status_code, 200)
        card_ids = {c["issue_id"] for col in dev_board.data["columns"].values() for c in col}
        self.assertIn(i_dev.issue_id, card_ids)
        self.assertNotIn(i_other.issue_id, card_ids)

    def test_backlog_rbac(self):
        """
        Backlog endpoint: ADMIN 200 (all projects), PM 200 (managed projects only,
        403 if filtering by unmanaged project), DEVELOPER/TESTER 403, ANON 401.
        """
        backlog_url = reverse("backlog-list")
        pm1_other_proj_url = f"{backlog_url}?project={self.project2.project_id}"
        pm2_other_proj_url = f"{backlog_url}?project={self.project1.project_id}"

        cases = [
            ("ADMIN", "GET", backlog_url, None, 200),
            ("PM1", "GET", backlog_url, None, 200),
            ("PM1", "GET", pm1_other_proj_url, None, 403),
            ("PM2", "GET", pm2_other_proj_url, None, 403),
            ("DEVELOPER", "GET", backlog_url, None, 403),
            ("TESTER", "GET", backlog_url, None, 403),
            ("ANON", "GET", backlog_url, None, 401),
        ]
        self._assert_matrix(cases)

        # Verify PM1 backlog list excludes project2 issues, while ADMIN sees both
        pm1_res = self._request("PM1", "GET", backlog_url)
        pm1_ids = {row["issue_id"] for row in pm1_res.data["results"]}
        self.assertIn(self.issue1.issue_id, pm1_ids)
        self.assertNotIn(self.issue2.issue_id, pm1_ids)

        admin_res = self._request("ADMIN", "GET", backlog_url)
        admin_ids = {row["issue_id"] for row in admin_res.data["results"]}
        self.assertIn(self.issue1.issue_id, admin_ids)
        self.assertIn(self.issue2.issue_id, admin_ids)
