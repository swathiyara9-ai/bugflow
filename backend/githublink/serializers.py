"""
Serializers for the githublink app.
"""
import re
from django.conf import settings
from django.utils.text import slugify
from rest_framework import serializers

from issues.models import Issue
from projects.models import Project

from .models import GitHubLink


def get_connected_repos_for_user(user):
    """
    Return a list of connected repository dicts for the given user.
    - ADMIN: all projects
    - PROJECT_MANAGER: managed projects only
    - DEVELOPER / TESTER: projects where they are assigned or reported issues

    Returns the single real repo from settings.GITHUB_REPO (default: "swathiyara9-ai/bugflow")
    for every project, keeping role scoping intact.
    If a project has an explicit custom github_repo set, that is also supported.
    """
    if user.role == "ADMIN":
        projects = Project.objects.all().order_by("project_id")
    elif user.role == "PROJECT_MANAGER":
        projects = Project.objects.filter(project_manager=user).order_by("project_id")
    else:
        from django.db.models import Q
        projects = Project.objects.filter(
            Q(issues__assigned_to=user) | Q(issues__created_by=user)
        ).distinct().order_by("project_id")

    repo_default = getattr(settings, "GITHUB_REPO", "swathiyara9-ai/bugflow")
    repos = []
    for p in projects:
        repo_name = (getattr(p, "github_repo", None) and p.github_repo.strip()) or repo_default
        repos.append({
            "repo": repo_name,
            "project_id": p.project_id,
            "project_name": p.project_name,
        })
    return repos


def is_repo_connected_for_issue_and_user(repo_str, issue, user):
    """
    Validate that repo_str matches a connected repository for the issue's project
    and that the user has authority over it (PM must manage the project).
    Supports settings.GITHUB_REPO, custom project.github_repo, and legacy fallback bugflow/<slug>.
    """
    if not repo_str or not issue:
        return False

    repo_clean = str(repo_str).strip().lower()

    # For PM, they must manage the project
    if user.role == "PROJECT_MANAGER":
        if issue.project.project_manager_id != user.user_id:
            return False

    # Check against the issue's project
    project = issue.project
    slug = slugify(project.project_name).lower()
    global_repo = getattr(settings, "GITHUB_REPO", "swathiyara9-ai/bugflow").strip().lower()
    valid_names = {
        global_repo,
        f"bugflow/{slug}",
        f"bugflow/{project.project_id.lower()}",
        f"{slug}",
    }
    if getattr(project, "github_repo", None) and project.github_repo.strip():
        valid_names.add(project.github_repo.strip().lower())

    if repo_clean in valid_names:
        return True

    # Also accept if the user's connected repos list explicitly contains it
    user_repos = {r["repo"].lower() for r in get_connected_repos_for_user(user)}
    return repo_clean in user_repos


class GitHubLinkSerializer(serializers.ModelSerializer):
    """Read serializer for GitHubLink references."""

    linked_by_name = serializers.CharField(source="linked_by.display_name", read_only=True)
    issue_id = serializers.CharField(source="issue.issue_id", read_only=True)

    class Meta:
        model = GitHubLink
        fields = [
            "id",
            "issue",
            "issue_id",
            "repo",
            "commit_sha",
            "commit_url",
            "commit_message",
            "linked_by",
            "linked_by_name",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "issue",
            "issue_id",
            "linked_by",
            "linked_by_name",
            "created_at",
        ]


class GitHubLinkCreateSerializer(serializers.Serializer):
    """Write serializer validating commit link creation."""

    issue_id = serializers.CharField(max_length=20, required=True)
    repo = serializers.CharField(max_length=200, required=True)
    commit_sha = serializers.CharField(max_length=40, required=True)
    commit_message = serializers.CharField(required=True)
    commit_url = serializers.URLField(max_length=500, required=False, allow_blank=True)

    def validate_issue_id(self, value):
        issue_id = str(value).strip()
        issue = Issue.objects.filter(issue_id=issue_id).select_related("project").first()
        if not issue:
            raise serializers.ValidationError(f"Issue '{issue_id}' not found.")
        return issue_id

    def validate(self, attrs):
        issue_id = attrs["issue_id"]
        repo = attrs["repo"].strip()
        commit_sha = attrs["commit_sha"].strip()
        commit_message = attrs["commit_message"].strip()

        if not commit_sha:
            raise serializers.ValidationError({"commit_sha": "commit_sha cannot be empty."})
        if not re.fullmatch(r"[0-9a-fA-F]{7,40}", commit_sha):
            raise serializers.ValidationError(
                {"commit_sha": "commit_sha must be 7 to 40 hexadecimal characters."}
            )
        if not commit_message:
            raise serializers.ValidationError({"commit_message": "commit_message cannot be empty."})

        request = self.context.get("request")
        user = request.user if request else None

        issue = Issue.objects.filter(issue_id=issue_id).select_related("project").first()
        if not issue:
            raise serializers.ValidationError({"issue_id": f"Issue '{issue_id}' not found."})

        if user and not is_repo_connected_for_issue_and_user(repo, issue, user):
            raise serializers.ValidationError({
                "repo": f"Repository '{repo}' is not connected to project '{issue.project_id}' for your role."
            })

        attrs["issue"] = issue
        attrs["repo"] = repo
        attrs["commit_sha"] = commit_sha
        attrs["commit_message"] = commit_message

        # Auto-compute commit_url if empty; otherwise it must point to the linked repository
        commit_url = attrs.get("commit_url", "").strip()
        if not commit_url:
            attrs["commit_url"] = f"https://github.com/{repo}/commit/{commit_sha}"
        elif not commit_url.startswith(f"https://github.com/{repo}/commit/"):
            raise serializers.ValidationError(
                {"commit_url": "commit_url must point to the linked repository on https://github.com."}
            )
        else:
            attrs["commit_url"] = commit_url

        return attrs
