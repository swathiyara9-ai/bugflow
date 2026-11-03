"""
Tests for assigning and removing issues from sprints and activity logging.
"""

from datetime import date
from rest_framework import status
from django.urls import reverse

from collaboration.models import Activity
from sprints.models import Sprint
from .test_helpers import SprintTestCase


class SprintAssignmentTests(SprintTestCase):
    """Test assign-issues and remove-issues endpoints."""

    def setUp(self):
        super().setUp()
        self.sprint1 = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Alpha Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
        )
        self.sprint_completed = Sprint.objects.create(
            sprint_id="SP-01-02",
            project=self.project1,
            sprint_name="Alpha Completed",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 14),
            status=Sprint.Status.COMPLETED,
        )

    def test_assign_issues_ok_and_logs_activity(self):
        self.auth(self.pm1)
        res = self.client.post(
            reverse("sprint-assign-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue1.issue_id, self.issue2.issue_id]},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.issue1.refresh_from_db()
        self.assertEqual(self.issue1.sprint, self.sprint1)

        # Check activity row created
        act = Activity.objects.filter(issue=self.issue1, action="SPRINT_ADDED").first()
        self.assertIsNotNone(act)
        self.assertEqual(act.actor, self.pm1)
        self.assertEqual(act.message, f"Added to sprint {self.sprint1.sprint_name}")

    def test_assign_cross_project_issue_rejected(self):
        self.auth(self.admin)
        res = self.client.post(
            reverse("sprint-assign-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue_p2.issue_id]},  # belongs to project2
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("does not belong to project", str(res.data))

    def test_assign_to_completed_sprint_rejected(self):
        self.auth(self.admin)
        res = self.client.post(
            reverse("sprint-assign-issues", kwargs={"sprint_id": self.sprint_completed.sprint_id}),
            {"issue_ids": [self.issue1.issue_id]},
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("completed sprint", str(res.data).lower())

    def test_assign_resolved_or_closed_issue_rejected(self):
        self.auth(self.pm1)
        res = self.client.post(
            reverse("sprint-assign-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue_resolved.issue_id]},
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("resolved or closed", str(res.data).lower())

    def test_remove_issues_ok_and_logs_activity(self):
        self.issue1.sprint = self.sprint1
        self.issue1.save()

        self.auth(self.pm1)
        res = self.client.post(
            reverse("sprint-remove-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue1.issue_id]},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.issue1.refresh_from_db()
        self.assertIsNone(self.issue1.sprint)

        # Check activity row created
        act = Activity.objects.filter(issue=self.issue1, action="SPRINT_REMOVED").first()
        self.assertIsNotNone(act)
        self.assertEqual(act.actor, self.pm1)
        self.assertEqual(act.message, f"Removed from sprint {self.sprint1.sprint_name}")

    def test_remove_from_completed_sprint_rejected(self):
        self.issue_resolved.sprint = self.sprint_completed
        self.issue_resolved.save()

        self.auth(self.admin)
        res = self.client.post(
            reverse("sprint-remove-issues", kwargs={"sprint_id": self.sprint_completed.sprint_id}),
            {"issue_ids": [self.issue_resolved.issue_id]},
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("completed sprint", str(res.data).lower())

    def test_unauthorized_user_cannot_assign_or_remove(self):
        self.auth(self.developer)
        res1 = self.client.post(
            reverse("sprint-assign-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue1.issue_id]},
        )
        self.assertEqual(res1.status_code, status.HTTP_403_FORBIDDEN)

        res2 = self.client.post(
            reverse("sprint-remove-issues", kwargs={"sprint_id": self.sprint1.sprint_id}),
            {"issue_ids": [self.issue1.issue_id]},
        )
        self.assertEqual(res2.status_code, status.HTTP_403_FORBIDDEN)

