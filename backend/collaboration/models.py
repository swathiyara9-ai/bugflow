"""
Collaboration models: Comment, Attachment, Activity (append-only history).
"""

import os
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Comment(models.Model):
    """A plain-text comment on an issue."""

    id = models.AutoField(primary_key=True)
    issue = models.ForeignKey(
        "issues.Issue", on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="comments"
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["issue", "created_at"], name="idx_comment_issue_created")]

    def __str__(self):
        return f"Comment {self.id} on {self.issue_id}"


def attachment_upload_path(instance, filename):
    """Store under media/attachments/<issue_id>/<uuid>.<ext>."""
    ext = os.path.splitext(filename or "")[1].lower()
    return f"attachments/{instance.issue_id}/{uuid.uuid4().hex}{ext}"


class Attachment(models.Model):
    """A file attached to an issue (served only through the download endpoint)."""

    id = models.AutoField(primary_key=True)
    issue = models.ForeignKey(
        "issues.Issue", on_delete=models.CASCADE, related_name="attachments"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="attachments"
    )
    file = models.FileField(upload_to=attachment_upload_path)
    original_name = models.CharField(max_length=150)
    content_type = models.CharField(max_length=100)
    size_bytes = models.PositiveIntegerField(default=0)
    description = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["issue", "created_at"], name="idx_attach_issue_created")]

    def __str__(self):
        return f"Attachment {self.id} on {self.issue_id}"


class Activity(models.Model):
    """Append-only history of changes to an issue."""

    ACTION_CHOICES = [
        ("CREATED", "Created"),
        ("UPDATED", "Updated"),
        ("ASSIGNED", "Assigned"),
        ("UNASSIGNED", "Unassigned"),
        ("STATUS_CHANGED", "Status changed"),
        ("COMMENT_ADDED", "Comment added"),
        ("COMMENT_DELETED", "Comment deleted"),
        ("ATTACHMENT_ADDED", "Attachment added"),
        ("ATTACHMENT_REMOVED", "Attachment removed"),
        ("SPRINT_ADDED", "Sprint added"),
        ("SPRINT_REMOVED", "Sprint removed"),
    ]

    id = models.AutoField(primary_key=True)
    issue = models.ForeignKey(
        "issues.Issue", on_delete=models.CASCADE, related_name="activities"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
    )
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    old_value = models.CharField(max_length=200, null=True, blank=True)
    new_value = models.CharField(max_length=200, null=True, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["issue", "created_at"], name="idx_activity_issue_created")]

    def __str__(self):
        return f"{self.action} on {self.issue_id}"
