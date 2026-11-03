"""
Tests for sprint board mapping, summaries, and backlog endpoint.
"""

from datetime import date
from rest_framework import status
from django.urls import reverse

from sprints.models import Sprint
from .test_helpers import SprintTestCase


class SprintBoardAndBacklogTests(SprintTestCase):
    """Test board endpoint, columns mapping, developer scoping, and backlog."""

    def setUp(self):
        super().setUp()
        self.sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint Alpha",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.ACTIVE,
        )
        # Assign issues to sprint
        # issue1: Open, assigned to developer
        self.issue1.sprint = self.sprint
        self.issue1.save()

        # issue2: In Progress, assigned to developer
        self.issue2.sprint = self.sprint
        self.issue2.save()

        # issue3: Testing, assigned to other_dev
        self.issue3.sprint = self.sprint
        self.issue3.save()

        # issue_resolved: Resolved, assigned to developer
        self.issue_resolved.sprint = self.sprint
        self.issue_resolved.save()

    def test_board_mapping_and_summary_admin(self):
        self.auth(self.admin)
        res = self.client.get(reverse("sprint-board", kwargs={"sprint_id": self.sprint.sprint_id}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        summary = data["summary"]
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["remaining"], 1)      # issue1 (Open)
        self.assertEqual(summary["in_progress"], 2)    # issue2 (In Progress) + issue3 (Testing)
        self.assertEqual(summary["completed"], 1)      # issue_resolved (Resolved)

        cols = data["columns"]
        # To Do column has issue1
        self.assertEqual(len(cols["todo"]), 1)
        self.assertEqual(cols["todo"][0]["issue_id"], self.issue1.issue_id)
        self.assertIn("priority_label", cols["todo"][0])
        self.assertIn("module", cols["todo"][0])

        # In Progress column has issue2 and issue3
        self.assertEqual(len(cols["in_progress"]), 2)
        in_prog_ids = [c["issue_id"] for c in cols["in_progress"]]
        self.assertIn(self.issue2.issue_id, in_prog_ids)
        self.assertIn(self.issue3.issue_id, in_prog_ids)

        # Done column has issue_resolved
        self.assertEqual(len(cols["done"]), 1)
        self.assertEqual(cols["done"][0]["issue_id"], self.issue_resolved.issue_id)

    def test_board_developer_scoping(self):
        # Developer is assigned to issue1, issue2, issue_resolved (NOT issue3)
        self.auth(self.developer)
        res = self.client.get(reverse("sprint-board", kwargs={"sprint_id": self.sprint.sprint_id}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        summary = data["summary"]
        # Developer only sees their 3 issues
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["remaining"], 1)      # issue1
        self.assertEqual(summary["in_progress"], 1)    # issue2 only (not issue3)
        self.assertEqual(summary["completed"], 1)      # issue_resolved

        cols = data["columns"]
        in_prog_ids = [c["issue_id"] for c in cols["in_progress"]]
        self.assertIn(self.issue2.issue_id, in_prog_ids)
        self.assertNotIn(self.issue3.issue_id, in_prog_ids)

    def test_backlog_access_and_scoping(self):
        # Developer and Tester get 403
        for user in [self.developer, self.tester]:
            self.auth(user)
            res = self.client.get(reverse("backlog-list"))
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Admin gets 200
        self.auth(self.admin)
        res = self.client.get(reverse("backlog-list"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # PM gets 200 for managed project
        self.auth(self.pm1)
        res_pm = self.client.get(reverse("backlog-list"), {"project": self.project1.project_id})
        self.assertEqual(res_pm.status_code, status.HTTP_200_OK)

        # PM gets 403 for unmanaged project
        res_unm = self.client.get(reverse("backlog-list"), {"project": self.project2.project_id})
        self.assertEqual(res_unm.status_code, status.HTTP_403_FORBIDDEN)

    def test_backlog_content_definition(self):
        # Issues in backlog must have sprint=None and status in Open, In Progress, Testing.
        # issue_closed (Closed) and issue_p2 (Open in Project 2)
        # unassign issue1 and issue2
        self.issue1.sprint = None
        self.issue1.save()

        self.auth(self.admin)
        res = self.client.get(reverse("backlog-list"), {"project": self.project1.project_id})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        backlog_ids = [item["issue_id"] for item in res.data["results"]]
        self.assertIn(self.issue1.issue_id, backlog_ids)
        # Closed issue must not be in backlog
        self.assertNotIn(self.issue_closed.issue_id, backlog_ids)
        # Sprint-assigned issues must not be in backlog
        self.assertNotIn(self.issue3.issue_id, backlog_ids)

    def test_backlog_search_filter(self):
        self.issue1.sprint = None
        self.issue1.title = "Special Search Keyword"
        self.issue1.save()

        self.auth(self.admin)
        res = self.client.get(reverse("backlog-list"), {"search": "Special Search"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = [item["issue_id"] for item in res.data["results"]]
        self.assertIn(self.issue1.issue_id, results)

