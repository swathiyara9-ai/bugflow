"""
Views for the githublink app.

- GET    /api/github/repos/         list connected repositories for the current user
- POST   /api/github/link/          link an issue to a GitHub commit (ADMIN/PM only)
- DELETE /api/github/links/<id>/    delete a linked commit (ADMIN any, PM managed project only)
- GET    /api/issues/{id}/github/   get GitHub references linked to an issue (anyone who can view the issue)
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminOrPM
from issues.models import Issue

from .models import GitHubLink
from .serializers import (
    GitHubLinkCreateSerializer,
    GitHubLinkSerializer,
    get_connected_repos_for_user,
)


class GitHubReposView(APIView):
    """
    GET /api/github/repos/
    Returns connected repositories for the current user:
    - ADMIN: all projects
    - PM: managed projects only
    - DEVELOPER / TESTER: their own projects (assigned or reported issues)
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        repos = get_connected_repos_for_user(request.user)
        return Response(repos, status=status.HTTP_200_OK)


class GitHubLinkCreateView(APIView):
    """
    POST /api/github/link/
    Links an issue to a GitHub commit.
    Only ADMIN and PM can link commits.
    Body: {issue_id, repo, commit_sha, commit_message, commit_url (optional)}
    """

    permission_classes = [IsAuthenticated, IsAdminOrPM]

    def post(self, request):
        serializer = GitHubLinkCreateSerializer(
            data=request.data, context={"request": request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        link = GitHubLink.objects.create(
            issue=data["issue"],
            repo=data["repo"],
            commit_sha=data["commit_sha"],
            commit_url=data["commit_url"],
            commit_message=data["commit_message"],
            linked_by=request.user,
        )
        out_serializer = GitHubLinkSerializer(link)
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)


class GitHubLinkDeleteView(APIView):
    """
    DELETE /api/github/links/<int:link_id>/
    Deletes a linked GitHub commit reference.
    - ADMIN: may delete any link.
    - PROJECT_MANAGER: may delete only links on issues of projects they manage.
    - DEVELOPER / TESTER: 403 Forbidden.
    - Unauthenticated: 401 Unauthorized.
    - Unknown id: 404 Not Found.
    """

    permission_classes = [IsAuthenticated, IsAdminOrPM]

    def delete(self, request, link_id):
        link = (
            GitHubLink.objects.select_related("issue__project")
            .filter(id=link_id)
            .first()
        )
        if not link:
            return Response(
                {"detail": f"GitHub link '{link_id}' not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.role == "PROJECT_MANAGER":
            if link.issue.project.project_manager_id != request.user.user_id:
                return Response(
                    {
                        "detail": "You do not have permission to delete links for this project."
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        link.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class IssueGitHubRefsView(APIView):
    """
    GET /api/issues/{id}/github/
    Returns the GitHub commit references linked to an issue.
    Anyone who can view the issue (DEVELOPER assigned only, others all).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):
        # Enforce issue visibility scoping
        if request.user.role == "DEVELOPER":
            issue = Issue.objects.filter(
                issue_id=issue_id, assigned_to=request.user
            ).first()
        else:
            issue = Issue.objects.filter(issue_id=issue_id).first()

        if not issue:
            return Response(
                {"detail": f"Issue '{issue_id}' not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        links = (
            GitHubLink.objects.filter(issue=issue)
            .select_related("linked_by")
            .order_by("-created_at", "-id")
        )
        serializer = GitHubLinkSerializer(links, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
