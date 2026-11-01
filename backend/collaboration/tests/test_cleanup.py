"""
Attachment cleanup tests: file removed on delete, failed upload leaves nothing,
DB-failure cleanup, rollback keeps an existing attachment's file.
"""
import glob
import os
from unittest import mock

from django.conf import settings
from django.db import transaction
from django.urls import reverse

from rest_framework import status

from .helpers import (
    CollabFixture,
    upload_file,
    VALID_PNG,
)
import collaboration.views as collab_views


class CleanupTests(CollabFixture):

    def _attachments_url(self):
        from django.urls import reverse
        return reverse("issue-attachments", args=[self.issue.issue_id])

    def _upload(self, user, name, content):
        self.login(user)
        return self.client.post(
            self._attachments_url(),
            {"file": upload_file(name, content)},
            format="multipart",
        )

    def _issue_attach_dir(self):
        return os.path.join(
            settings.MEDIA_ROOT, "attachments", str(self.issue.issue_id)
        )

    def _dir_files(self):
        d = self._issue_attach_dir()
        if not os.path.isdir(d):
            return []
        return glob.glob(os.path.join(d, "*"))

    # --- deleting an attachment removes its file ---

    def test_deleting_attachment_removes_its_file(self):
        from ..models import Attachment

        res = self._upload(self.tester, "rm.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        att_id = res.data["id"]
        att = Attachment.objects.get(id=att_id)
        path = att.file.path
        self.assertTrue(os.path.exists(path))

        self.login(self.tester)  # author may delete
        res = self.client.delete(
            reverse("issue-attachment-detail", args=[self.issue.issue_id, att_id])
        )
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(os.path.exists(path), "file should be removed")
        self.assertFalse(Attachment.objects.filter(id=att_id).exists())

    # --- deleting an issue removes all its files ---

    def test_deleting_issue_removes_all_its_files(self):
        from ..models import Attachment

        self._upload(self.tester, "a.png", VALID_PNG)
        self._upload(self.tester, "b.png", VALID_PNG)
        paths = [a.file.path for a in Attachment.objects.filter(issue=self.issue)]
        for p in paths:
            self.assertTrue(os.path.exists(p))

        self.login(self.admin)
        res = self.client.delete(reverse("issue-detail", args=[self.issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        for p in paths:
            self.assertFalse(os.path.exists(p), f"file should be removed: {p}")

    # --- a failed upload leaves no file and no row ---

    def test_failed_upload_leaves_no_file_and_no_row(self):
        from ..models import Attachment

        before = Attachment.objects.filter(issue=self.issue).count()
        res = self._upload(self.tester, "evil.exe", b"\xff\xd8\xff")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Attachment.objects.filter(issue=self.issue).count(), before)
        self.assertEqual(self._dir_files(), [], "no file should be left on disk")

    # --- database step fails after saving the file -> no file remains ---

    def test_db_failure_after_file_save_removes_file(self):
        from ..models import Attachment

        self.login(self.tester)
        with self.assertRaises(Exception):
            with mock.patch.object(
                collab_views, "log_activity", side_effect=Exception("db step failed")
            ):
                self.client.post(
                    self._attachments_url(),
                    {"file": upload_file("boom.png", VALID_PNG)},
                    format="multipart",
                )
        self.assertEqual(Attachment.objects.filter(issue=self.issue).count(), 0)
        self.assertEqual(
            self._dir_files(), [], "no orphan file should remain after DB failure"
        )

    # --- surrounding transaction rolls back -> file kept for existing attachment ---

    def test_rollback_keeps_file_and_row(self):
        from ..models import Attachment

        att = Attachment.objects.create(
            issue=self.issue,
            uploaded_by=self.tester,
            file=upload_file("keep.png", VALID_PNG),
            original_name="keep.png",
            content_type="image/png",
            size_bytes=len(VALID_PNG),
        )
        path = att.file.path
        att_pk = att.pk
        self.assertTrue(os.path.exists(path))

        try:
            with transaction.atomic():
                att.delete()
                raise RuntimeError("force rollback")
        except RuntimeError:
            pass

        # Rollback restored the row; the file was never touched by model.delete().
        self.assertTrue(Attachment.objects.filter(pk=att_pk).exists())
        self.assertTrue(os.path.exists(path), "file must survive the rollback")
