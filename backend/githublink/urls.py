"""
URL routes for the githublink app (mounted under /api/).
"""

from django.urls import path

from . import views

urlpatterns = [
    # List connected repositories for the current user
    path("github/repos/", views.GitHubReposView.as_view(), name="github-repos"),
    # Link an issue to a GitHub commit (ADMIN/PM only)
    path("github/link/", views.GitHubLinkCreateView.as_view(), name="github-link"),
    # Delete a linked commit reference (ADMIN any, PM managed project only)
    path(
        "github/links/<int:link_id>/",
        views.GitHubLinkDeleteView.as_view(),
        name="github-link-delete",
    ),
    # Get GitHub references linked to an issue
    path(
        "issues/<str:issue_id>/github/",
        views.IssueGitHubRefsView.as_view(),
        name="issue-github-refs",
    ),
]
