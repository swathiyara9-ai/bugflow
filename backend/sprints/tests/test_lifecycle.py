"""
Tests for sprint lifecycle: create, edit, start, complete, delete and role permissions.
"""

from datetime import date
from rest_framework import status
from django.urls import reverse

from sprints.models import Sprint
from .test_helpers import SprintTestCase


class SprintLifecycleTests(SprintTestCase):
    """Test sprint lifecycle API endpoints and role access."""

    def test_list_sprints_filters(self):
        Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.ACTIVE,
        )
        Sprint.objects.create(
            sprint_id="SP-02-01",
            project=self.project2,
            sprint_name="Sprint B",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
        )
        self.auth(self.developer)
        res = self.client.get(reverse("sprint-list"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 2)

        # Filter by project
        res_p1 = self.client.get(reverse("sprint-list"), {"project": "PRJ-001"})
        self.assertEqual(res_p1.data["count"], 1)
        self.assertEqual(res_p1.data["results"][0]["sprint_id"], "SP-01-01")

        # Filter by status
        res_act = self.client.get(reverse("sprint-list"), {"status": "ACTIVE"})
        self.assertEqual(res_act.data["count"], 1)
        self.assertEqual(res_act.data["results"][0]["sprint_id"], "SP-01-01")

    def test_create_sprint_as_admin_any_project(self):
        self.auth(self.admin)
        res = self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "New Alpha Sprint",
                "goal": "Admin sprint goal",
                "start_date": "2025-05-01",
                "end_date": "2025-05-14",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["sprint_id"], "SP-01-01")
        self.assertEqual(res.data["status"], "PLANNED")

    def test_create_sprint_as_pm_managed_project(self):
        self.auth(self.pm1)  # manages project1
        res = self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "PM Sprint 1",
                "start_date": "2025-05-01",
                "end_date": "2025-05-14",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["created_by"], self.pm1.user_id)

    def test_create_sprint_as_pm_unmanaged_project_403(self):
        self.auth(self.pm2)  # manages project2, NOT project1
        res = self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "Intruder Sprint",
                "start_date": "2025-05-01",
                "end_date": "2025-05-14",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_sprint_as_developer_or_tester_403(self):
        for user in [self.developer, self.tester]:
            self.auth(user)
            res = self.client.post(
                reverse("sprint-list"),
                {
                    "project": self.project1.project_id,
                    "sprint_name": "Unauthorized Sprint",
                    "start_date": "2025-05-01",
                    "end_date": "2025-05-14",
                },
            )
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_sprint_invalid_dates_and_duplicate_name(self):
        self.auth(self.admin)
        # Invalid dates: end < start
        res1 = self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "Bad Dates Sprint",
                "start_date": "2025-05-14",
                "end_date": "2025-05-01",
            },
        )
        self.assertEqual(res1.status_code, status.HTTP_400_BAD_REQUEST)

        # Duplicate name
        self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "Unique Name",
                "start_date": "2025-05-01",
                "end_date": "2025-05-14",
            },
        )
        res2 = self.client.post(
            reverse("sprint-list"),
            {
                "project": self.project1.project_id,
                "sprint_name": "Unique Name",
                "start_date": "2025-05-15",
                "end_date": "2025-05-28",
            },
        )
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_edit_sprint(self):
        sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint Alpha",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
        )
        self.auth(self.pm1)
        res = self.client.patch(
            reverse("sprint-detail", kwargs={"sprint_id": sprint.sprint_id}),
            {"goal": "Updated sprint goal"},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["goal"], "Updated sprint goal")

    def test_edit_completed_sprint_fails(self):
        sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint Alpha",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.COMPLETED,
        )
        self.auth(self.admin)
        res = self.client.patch(
            reverse("sprint-detail", kwargs={"sprint_id": sprint.sprint_id}),
            {"goal": "Try to edit completed"},
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Completed sprints cannot be edited", res.data["detail"])

    def test_start_sprint_lifecycle(self):
        sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
        )
        self.auth(self.pm1)
        res = self.client.post(reverse("sprint-start", kwargs={"sprint_id": sprint.sprint_id}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "ACTIVE")

    def test_single_active_sprint_per_project_rule(self):
        Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Active Sprint",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.ACTIVE,
        )
        sprint2 = Sprint.objects.create(
            sprint_id="SP-01-02",
            project=self.project1,
            sprint_name="Planned Sprint",
            start_date=date(2025, 2, 15),
            end_date=date(2025, 2, 28),
            status=Sprint.Status.PLANNED,
        )
        self.auth(self.pm1)
        res = self.client.post(reverse("sprint-start", kwargs={"sprint_id": sprint2.sprint_id}))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already active", str(res.data))

    def test_complete_sprint_automation_and_unfinished_issues(self):
        sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint to complete",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.ACTIVE,
        )
        # Assign unfinished (issue1, issue2) and finished (issue_resolved)
        self.issue1.sprint = sprint
        self.issue1.save()
        self.issue2.sprint = sprint
        self.issue2.save()
        self.issue_resolved.sprint = sprint
        self.issue_resolved.save()

        self.auth(self.pm1)
        res = self.client.post(reverse("sprint-complete", kwargs={"sprint_id": sprint.sprint_id}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "COMPLETED")

        # Unfinished issues return to backlog
        self.issue1.refresh_from_db()
        self.issue2.refresh_from_db()
        self.issue_resolved.refresh_from_db()

        self.assertIsNone(self.issue1.sprint)
        self.assertIsNone(self.issue2.sprint)
        # Resolved issue stays in completed sprint
        self.assertEqual(self.issue_resolved.sprint, sprint)

    def test_delete_sprint_rules(self):
        sprint_empty = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Empty Planned",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
        )
        sprint_active = Sprint.objects.create(
            sprint_id="SP-01-02",
            project=self.project1,
            sprint_name="Active Sprint",
            start_date=date(2025, 2, 15),
            end_date=date(2025, 2, 28),
            status=Sprint.Status.ACTIVE,
        )
        sprint_with_issue = Sprint.objects.create(
            sprint_id="SP-01-03",
            project=self.project1,
            sprint_name="Planned With Issue",
            start_date=date(2025, 3, 1),
            end_date=date(2025, 3, 14),
            status=Sprint.Status.PLANNED,
        )
        self.issue1.sprint = sprint_with_issue
        self.issue1.save()

        self.auth(self.pm1)
        # Active sprint cannot be deleted
        res_act = self.client.delete(reverse("sprint-detail", kwargs={"sprint_id": sprint_active.sprint_id}))
        self.assertEqual(res_act.status_code, status.HTTP_400_BAD_REQUEST)

        # Sprint with issue cannot be deleted
        res_iss = self.client.delete(reverse("sprint-detail", kwargs={"sprint_id": sprint_with_issue.sprint_id}))
        self.assertEqual(res_iss.status_code, status.HTTP_400_BAD_REQUEST)

        # Empty planned sprint can be deleted
        res_ok = self.client.delete(reverse("sprint-detail", kwargs={"sprint_id": sprint_empty.sprint_id}))
        self.assertEqual(res_ok.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Sprint.objects.filter(pk="SP-01-01").exists())

