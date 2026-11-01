"""
Comment API tests: role matrix, body validation, edit/delete rules,
comments allowed on a Closed issue.
"""
import time

from rest_framework import status

from .helpers import CollabFixture, upload_file, VALID_TXT


class CommentTests(CollabFixture):
    URL = "issue-comments"

    def _comments_url(self, issue=None):
        from django.urls import reverse
        return reverse(self.URL, args=[(issue or self.issue).issue_id])

    def _comment_detail_url(self, comment_id, issue=None):
        from django.urls import reverse
        return reverse("issue-comment-detail", args=[(issue or self.issue).issue_id, comment_id])

    def _add(self, user, body="A comment.", issue=None):
        self.login(user)
        return self.client.post(self._comments_url(issue), {"body": body}, format="json")

    # --- role matrix for ADD ---

    def test_add_as_tester_ok(self):
        res = self._add(self.tester)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_add_as_admin_and_pm_ok(self):
        for user in (self.admin, self.pm):
            res = self._add(user)
            self.assertEqual(res.status_code, status.HTTP_201_CREATED, user.role)

    def test_add_as_developer_assigned_ok(self):
        res = self._add(self.dev_assigned)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_add_developer_unassigned_404(self):
        res = self._add(self.dev_unassigned)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # --- body validation ---

    def test_add_empty_body_400(self):
        res = self._add(self.tester, body="")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("body", res.data)

    def test_add_spaces_only_body_400(self):
        res = self._add(self.tester, body="   ")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_2001_chars_400(self):
        res = self._add(self.tester, body="x" * 2001)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_2000_chars_ok(self):
        res = self._add(self.tester, body="x" * 2000)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    # --- edit / delete ---

    def test_edit_own_ok_is_edited(self):
        self.login(self.tester)
        res = self.client.post(self._comments_url(), {"body": "First"}, format="json")
        cid = res.data["id"]
        self.login(self.tester)
        res = self.client.patch(
            self._comment_detail_url(cid), {"body": "First (edited)"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["is_edited"])
        self.assertEqual(res.data["body"], "First (edited)")

    def test_edit_another_users_comment_403(self):
        self.login(self.tester)
        res = self.client.post(self._comments_url(), {"body": "Mine"}, format="json")
        cid = res.data["id"]
        self.login(self.dev_assigned)
        res = self.client.patch(
            self._comment_detail_url(cid), {"body": "Not yours"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_by_author_ok(self):
        self.login(self.tester)
        res = self.client.post(self._comments_url(), {"body": "Bye"}, format="json")
        cid = res.data["id"]
        self.login(self.tester)
        res = self.client.delete(self._comment_detail_url(cid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_by_admin_ok(self):
        self.login(self.tester)
        res = self.client.post(self._comments_url(), {"body": "Bye"}, format="json")
        cid = res.data["id"]
        self.login(self.admin)
        res = self.client.delete(self._comment_detail_url(cid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_by_pm_ok(self):
        self.login(self.tester)
        res = self.client.post(self._comments_url(), {"body": "Bye"}, format="json")
        cid = res.data["id"]
        self.login(self.pm)
        res = self.client.delete(self._comment_detail_url(cid))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_tester_cannot_delete_anothers_comment_403(self):
        self.login(self.dev_assigned)
        res = self.client.post(self._comments_url(), {"body": "Dev comment"}, format="json")
        cid = res.data["id"]
        self.login(self.tester)
        res = self.client.delete(self._comment_detail_url(cid))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # --- Closed issue ---

    def test_comments_allowed_on_closed_issue(self):
        from django.urls import reverse
        self.login(self.tester)
        self.client.post(
            reverse("issue-status", args=[self.issue.issue_id]),
            {"status": "Closed"},
            format="json",
        )
        res = self._add(self.tester)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    # --- list oldest first ---

    def test_list_oldest_first(self):
        self.login(self.tester)
        self.client.post(self._comments_url(), {"body": "First"}, format="json")
        time.sleep(0.02)  # ensure distinct created_at so ordering is deterministic
        self.client.post(self._comments_url(), {"body": "Second"}, format="json")
        res = self.client.get(self._comments_url())
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        bodies = [c["body"] for c in res.data["results"]]
        self.assertEqual(bodies, ["First", "Second"])
