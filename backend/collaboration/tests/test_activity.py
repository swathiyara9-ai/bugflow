"""
Activity history tests: rows for create / PATCH / assign / unassign / status /
comment add-delete / attachment add-remove, rollback, newest-first pagination,
read-only API and admin.
"""
from unittest.mock import Mock

from django.contrib.admin import AdminSite
from django.urls import reverse

from rest_framework import status

from .helpers import CollabFixture, upload_file, VALID_PNG
from ..models import Activity


class ActivityTests(CollabFixture):

    def _act(self):
        from django.urls import reverse
        return reverse("issue-activity", args=[self.issue.issue_id])

    def _activities(self, newest_first=True):
        qs = self.issue.activities.all()
        return qs.order_by("-created_at" if newest_first else "created_at")

    def _latest(self, action=None):
        qs = self._activities(newest_first=True)
        if action:
            qs = qs.filter(action=action)
        return qs.first()

    # --- issue create ---

    def test_activity_row_on_issue_create(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-list-create"), {
            "title": "New issue", "description": "d", "issue_type": "Bug",
            "severity": "High", "priority": "P1", "project": "PRJ-001",
            "module": "Login",
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        from issues.models import Issue
        new_issue = Issue.objects.get(issue_id=res.data["issue_id"])
        row = new_issue.activities.filter(action="CREATED").first()
        self.assertIsNotNone(row)
        self.assertEqual(row.actor, self.tester)
        self.assertEqual(row.message, "Issue created by Tester One")

    # --- PATCH ---

    def test_activity_row_on_patch(self):
        self.login(self.tester)  # tester created the issue, may edit it
        res = self.client.patch(reverse("issue-detail", args=[self.issue.issue_id]),
                                {"title": "Renamed"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        row = self._latest("UPDATED")
        self.assertEqual(row.actor, self.tester)
        self.assertIn("title", row.message)
        self.assertIn("→", row.message)

    def test_no_activity_row_when_patch_nothing_changed(self):
        self.login(self.tester)
        before = self.issue.activities.count()
        self.client.patch(reverse("issue-detail", args=[self.issue.issue_id]),
                          {"title": "Existing issue"}, format="json")
        self.assertEqual(self.issue.activities.count(), before)

    # --- assign / unassign ---

    def test_activity_row_on_assign(self):
        self.login(self.admin)
        res = self.client.post(reverse("issue-assign", args=[self.issue.issue_id]),
                               {"assigned_to": self.dev_unassigned.user_id},
                               format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        row = self._latest("ASSIGNED")
        self.assertEqual(row.actor, self.admin)
        self.assertEqual(row.message, "Assigned to Dev Unassigned")

    def test_activity_row_on_unassign(self):
        self.login(self.admin)
        res = self.client.post(reverse("issue-assign", args=[self.issue.issue_id]),
                               {"assigned_to": None}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        row = self._latest("UNASSIGNED")
        self.assertEqual(row.actor, self.admin)
        self.assertEqual(row.message, "Unassigned")

    # --- status change ---

    def test_activity_row_on_status_change(self):
        self.login(self.dev_assigned)  # assigned developer may Open -> In Progress
        res = self.client.post(reverse("issue-status", args=[self.issue.issue_id]),
                               {"status": "In Progress"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        row = self._latest("STATUS_CHANGED")
        self.assertEqual(row.actor, self.dev_assigned)
        self.assertEqual(row.message, "Status changed from Open to In Progress")

    # --- comment add / delete ---

    def test_activity_row_on_comment_add(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-comments", args=[self.issue.issue_id]),
                               {"body": "Hello"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        row = self._latest("COMMENT_ADDED")
        self.assertEqual(row.actor, self.tester)
        self.assertEqual(row.message, "Comment added")

    def test_activity_row_on_comment_delete(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-comments", args=[self.issue.issue_id]),
                               {"body": "Temp"}, format="json")
        cid = res.data["id"]
        self.login(self.tester)
        self.client.delete(reverse("issue-comment-detail",
                                   args=[self.issue.issue_id, cid]))
        row = self._latest("COMMENT_DELETED")
        self.assertEqual(row.actor, self.tester)
        self.assertEqual(row.message, "Comment deleted")

    # --- attachment add / remove ---

    def test_activity_row_on_attachment_add(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-attachments", args=[self.issue.issue_id]),
                               {"file": upload_file("x.png", VALID_PNG)},
                               format="multipart")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        row = self._latest("ATTACHMENT_ADDED")
        self.assertEqual(row.actor, self.tester)
        self.assertEqual(row.message, "Attachment added: x.png")

    def test_activity_row_on_attachment_remove(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-attachments", args=[self.issue.issue_id]),
                               {"file": upload_file("y.png", VALID_PNG)},
                               format="multipart")
        aid = res.data["id"]
        self.login(self.tester)
        self.client.delete(reverse("issue-attachment-detail",
                                   args=[self.issue.issue_id, aid]))
        row = self._latest("ATTACHMENT_REMOVED")
        self.assertEqual(row.actor, self.tester)
        self.assertEqual(row.message, "Attachment removed: y.png")

    # --- failed change leaves no row ---

    def test_failed_change_leaves_no_activity_row(self):
        self.login(self.dev_assigned)
        before = self.issue.activities.count()
        res = self.client.post(reverse("issue-status", args=[self.issue.issue_id]),
                               {"status": "Testing"}, format="json")  # Open -> Testing invalid
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.issue.activities.count(), before)

    # --- list newest first and paginated ---

    def test_activity_list_newest_first(self):
        self.login(self.tester)
        self.client.post(reverse("issue-comments", args=[self.issue.issue_id]),
                         {"body": "A"}, format="json")
        self.client.post(reverse("issue-comments", args=[self.issue.issue_id]),
                         {"body": "B"}, format="json")
        res = self.client.get(self._act())
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get("results", res.data)
        dates = [r["created_at"] for r in results]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_activity_list_paginated(self):
        for i in range(25):
            Activity.objects.create(issue=self.issue, actor=self.tester,
                                    action="COMMENT_ADDED",
                                    message=f"Comment added {i}")
        self.login(self.tester)
        res = self.client.get(self._act())
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 25)
        self.assertEqual(len(res.data["results"]), 20)
        self.assertIsNotNone(res.data["next"])

    # --- activity is append-only through the API ---

    def test_activity_refuses_patch_put_delete(self):
        self.login(self.tester)
        url = self._act()
        for method in ("patch", "put", "delete"):
            res = getattr(self.client, method)(url, {}, format="json")
            self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED,
                             method.upper())

    # --- activity is read-only in the Django admin ---

    def test_activity_readonly_in_admin(self):
        from collaboration.admin import ActivityAdmin
        admin = ActivityAdmin(Activity, AdminSite())
        req = Mock()
        self.assertFalse(admin.has_add_permission(req))
        self.assertFalse(admin.has_change_permission(req))
        self.assertFalse(admin.has_delete_permission(req))
        self.assertEqual(set(admin.readonly_fields),
                         {f.name for f in Activity._meta.fields})

