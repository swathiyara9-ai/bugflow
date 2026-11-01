"""
Attachment API tests: accepted extensions, rejected types, renamed fake file,
oversize, 11th file, traversal-style name, client content type ignored.
"""
import os
import glob

from rest_framework import status

from .helpers import (
    CollabFixture,
    upload_file,
    VALID_PNG,
    VALID_JPG,
    VALID_PDF,
    VALID_TXT,
    VALID_LOG,
)


class AttachmentTests(CollabFixture):

    def _attachments_url(self, issue=None):
        from django.urls import reverse
        return reverse("issue-attachments", args=[(issue or self.issue).issue_id])

    def _upload(self, user, name, content, content_type="application/octet-stream",
                issue=None, description="a file"):
        self.login(user)
        return self.client.post(
            self._attachments_url(issue),
            {"file": upload_file(name, content, content_type),
             "description": description},
            format="multipart",
        )

    def _make_attachments(self, count, issue=None, user=None):
        from ..models import Attachment
        issue = issue or self.issue
        user = user or self.tester
        created = []
        for i in range(count):
            a = Attachment.objects.create(
                issue=issue, uploaded_by=user,
                file=upload_file(f"existing_{i}.png", VALID_PNG),
                original_name=f"existing_{i}.png",
                content_type="image/png",
                size_bytes=len(VALID_PNG),
            )
            created.append(a)
        return created

    # --- accepted extensions ---

    def test_upload_png_ok(self):
        res = self._upload(self.tester, "screenshot.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "image/png")

    def test_upload_jpg_ok(self):
        res = self._upload(self.tester, "photo.jpg", VALID_JPG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "image/jpeg")

    def test_upload_pdf_ok(self):
        res = self._upload(self.tester, "report.pdf", VALID_PDF)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "application/pdf")

    def test_upload_txt_ok(self):
        res = self._upload(self.tester, "note.txt", VALID_TXT)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "text/plain")

    def test_upload_log_ok(self):
        res = self._upload(self.tester, "app.log", VALID_LOG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "text/plain")

    # --- rejected extensions ---

    def test_upload_exe_rejected(self):
        res = self._upload(self.tester, "evil.exe", b"\xff\xd8\xff")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_html_rejected(self):
        res = self._upload(self.tester, "evil.html", b"<html>")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_svg_rejected(self):
        res = self._upload(self.tester, "evil.svg", b"<svg>")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- renamed fake file (text saved as .png) ---

    def test_upload_renamed_fake_png_rejected(self):
        res = self._upload(self.tester, "image.png", VALID_TXT)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- oversize (> 5 MB) ---

    def test_upload_over_5mb_rejected(self):
        big = b"x" * (5 * 1024 * 1024 + 1)
        res = self._upload(self.tester, "big.txt", big)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- 11th file rejected ---

    def test_upload_11th_file_rejected(self):
        self._make_attachments(10)
        res = self._upload(self.tester, "number_eleven.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- traversal-style name stored safely, shown name sanitized ---

    def test_upload_traversal_name_sanitized(self):
        res = self._upload(self.tester, "..\\..\\x.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["original_name"], "x.png")
        from ..models import Attachment
        att = Attachment.objects.get(id=res.data["id"])
        self.assertEqual(att.original_name, "x.png")
        # Stored under a random uuid name inside media/attachments/<issue_id>/
        path = att.file.path
        self.assertTrue(os.path.exists(path))
        self.assertIn(
            os.path.join("attachments", str(self.issue.issue_id)).replace("\\", "/"),
            path.replace("\\", "/"),
        )
        base = os.path.basename(path)
        self.assertTrue(base.endswith(".png"))
        self.assertNotEqual(base, "x.png")
        self.assertNotEqual(base, "..\\..\\x.png")

    # --- client-sent content type is ignored ---

    def test_upload_ignores_client_content_type(self):
        res = self._upload(
            self.tester, "note.txt", VALID_TXT,
            content_type="text/html",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["content_type"], "text/plain")
