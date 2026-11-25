"""
GitHubLink model – links bug issues with GitHub commits.

Matches prd.md Day 5 / Chunk M3.5 requirements.
"""

from django.conf import settings
from django.db import models


class GitHubLink(models.Model):
    """A link between a BugFlow Issue and a GitHub commit."""

    issue = models.ForeignKey(
        "issues.Issue",
        on_delete=models.CASCADE,
        related_name="github_links",
    )
    repo = models.CharField(
        max_length=200,
        help_text="GitHub repository in owner/name format, e.g. 'bugflow/online-shopping'",
    )
    commit_sha = models.CharField(
        max_length=40,
        help_text="Commit SHA (short or full)",
    )
    commit_url = models.URLField(
        max_length=500,
        help_text="Direct link to the commit on GitHub",
    )
    commit_message = models.TextField(
        help_text="Commit commit message headline or full message",
    )
    linked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="linked_commits",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "GitHub Link"
        verbose_name_plural = "GitHub Links"

    def __str__(self):
        return f"{self.issue_id} -> {self.repo}@{self.commit_sha[:7]}"
