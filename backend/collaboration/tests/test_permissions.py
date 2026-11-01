"""
Permission tests for comments, attachments and activity: who can read, upload,
edit, delete and download, per role. Reuses tests/helpers.py.
"""
from django.urls import reverse

from rest_framework import status

from .helpers import CollabFixture, upload_file, VALID_PNG


class PermissionTests(CollabFixture):

    def _attachments_url(self):
        return reverse("issue-attachments", args=[self.issue.issue_id])

    def _attachment_detail_url(self, attachment_id):
        return reverse(
            "issue-attachment-detail", args=[self.issue.issue_id, attachment_id]
        )

    def _activity_url(self):
        return reverse("issue-activity", args=[self.issue.issue_id])

    def _comments_url(self):
        return reverse("issue-comments", args=[self.issue.issue_id])

    def _comment_detail_url(self, comment_id):
        return reverse(
            "issue-comment-detail", args=[self.issue.issue_id, comment_id]
        )

    def _upload(self, user, name="perm.png", content=VALID_PNG):
        self.login(user)
        return self.client.post(
            self._attachments_url(),
            {"file": upload_file(name, content)},
            format="multipart",
        )

    def _create_attachment(self, user):
        """Upload one attachment as ``user`` and return its id."""
        res = self._upload(user)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        return res.data["id"]

    def _create_comment(self, user, body="Perm comment"):
        self.login(user)
        res = self.client.post(self._comments_url(), {"body": body}, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        return res.data["id"]

    # --- attachment list per role ---

    def test_attachment_list_admin_ok(self):
        self._create_attachment(self.tester)
        self.login(self.admin)
        res = self.client.get(self._attachments_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_attachment_list_pm_ok(self):
        self._create_attachment(self.tester)
        self.login(self.pm)
        res = self.client.get(self._attachments_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_attachment_list_assigned_developer_ok(self):
        self._create_attachment(self.tester)
        self.login(self.dev_assigned)  # assigned to the issue
        res = self.client.get(self._attachments_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_attachment_list_unassigned_developer_404(self):
        self._create_attachment(self.tester)
        self.login(self.dev_unassigned)  # not assigned -> cannot see the issue
        res = self.client.get(self._attachments_url())
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_attachment_list_tester_ok(self):
        self._create_attachment(self.tester)
        self.login(self.tester)
        res = self.client.get(self._attachments_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # --- upload per role ---

    def test_upload_assigned_developer_ok(self):
        res = self._upload(self.dev_assigned)  # assigned to the issue
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_upload_unassigned_developer_404(self):
        res = self._upload(self.dev_unassigned)  # not assigned to the issue
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # --- attachment delete per role ---

    def test_attachment_delete_by_uploader_ok(self):
        aid = self._create_attachment(self.tester)
        self.login(self.tester)
        res = self.client.delete(self._attachment_detail_url(aid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_attachment_delete_by_admin_ok(self):
        aid = self._create_attachment(self.tester)
        self.login(self.admin)
        res = self.client.delete(self._attachment_detail_url(aid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_attachment_delete_by_pm_ok(self):
        aid = self._create_attachment(self.tester)
        self.login(self.pm)
        res = self.client.delete(self._attachment_detail_url(aid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_attachment_delete_by_tester_not_uploader_403(self):
        aid = self._create_attachment(self.dev_assigned)
        self.login(self.tester)  # not the uploader
        res = self.client.delete(self._attachment_detail_url(aid))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_attachment_delete_by_assigned_dev_not_uploader_403(self):
        aid = self._create_attachment(self.tester)
        self.login(self.dev_assigned)  # can see the issue but is not the uploader
        res = self.client.delete(self._attachment_detail_url(aid))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # --- activity list per role ---

    def test_activity_list_assigned_developer_ok(self):
        self.login(self.dev_assigned)
        res = self.client.get(self._activity_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_activity_list_unassigned_developer_404(self):
        self.login(self.dev_unassigned)
        res = self.client.get(self._activity_url())
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # --- comments list per role ---

    def test_comments_list_unassigned_developer_404(self):
        self.login(self.dev_unassigned)
        res = self.client.get(self._comments_url())
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # --- comment edit: only the author edits; ADMIN of another's comment is 403 ---

    def test_comment_edit_by_admin_of_anothers_comment_403(self):
        cid = self._create_comment(self.tester, "Original")
        self.login(self.admin)
        res = self.client.patch(
            self._comment_detail_url(cid), {"body": "Admin tried"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_comment_edit_by_author_ok(self):
        cid = self._create_comment(self.tester, "Original")
        self.login(self.tester)
        res = self.client.patch(
            self._comment_detail_url(cid), {"body": "Edited by author"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
