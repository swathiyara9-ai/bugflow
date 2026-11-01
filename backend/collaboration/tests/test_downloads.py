"""
Attachment download tests: same bytes come back, security headers,
developer-on-unassigned-issue gets 404, no public media route.
"""
from django.urls import reverse

from rest_framework import status

from .helpers import CollabFixture, upload_file, VALID_PNG, VALID_PDF


class DownloadTests(CollabFixture):

    def _upload(self, user, name, content, issue=None):
        self.login(user)
        return self.client.post(
            reverse("issue-attachments", args=[(issue or self.issue).issue_id]),
            {"file": upload_file(name, content)},
            format="multipart",
        )

    def _download_url(self, attachment_id, issue=None):
        return reverse(
            "issue-attachment-download",
            args=[(issue or self.issue).issue_id, attachment_id],
        )

    def test_download_returns_same_bytes(self):
        res = self._upload(self.tester, "screenshot.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        att_id = res.data["id"]
        self.login(self.tester)
        res = self.client.get(self._download_url(att_id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.content, VALID_PNG)

    def test_download_security_headers(self):
        res = self._upload(self.tester, "report.pdf", VALID_PDF)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.login(self.tester)
        res = self.client.get(self._download_url(res.data["id"]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res["Content-Type"], "application/pdf")
        self.assertEqual(res["X-Content-Type-Options"], "nosniff")
        disposition = res["Content-Disposition"]
        self.assertTrue(disposition.startswith("attachment"))
        self.assertIn("report.pdf", disposition)

    def test_download_developer_unassigned_404(self):
        res = self._upload(self.tester, "screenshot.png", VALID_PNG)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        att_id = res.data["id"]
        # dev_unassigned is not assigned to the issue -> cannot see it -> 404
        self.login(self.dev_unassigned)
        res = self.client.get(self._download_url(att_id))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_media_route_returns_404_no_public_route(self):
        # No MEDIA_URL route is registered; anything under /media/ is 404.
        res = self.client.get("/media/anything.png")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
