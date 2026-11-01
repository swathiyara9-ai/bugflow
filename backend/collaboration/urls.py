from django.urls import path

from . import views

urlpatterns = [
    path("issues/<str:issue_id>/comments/", views.CommentListCreateView.as_view(), name="issue-comments"),
    path("issues/<str:issue_id>/comments/<int:comment_id>/", views.CommentDetailView.as_view(), name="issue-comment-detail"),
    path("issues/<str:issue_id>/attachments/", views.AttachmentListCreateView.as_view(), name="issue-attachments"),
    path("issues/<str:issue_id>/attachments/<int:attachment_id>/", views.AttachmentDetailView.as_view(), name="issue-attachment-detail"),
    path("issues/<str:issue_id>/attachments/<int:attachment_id>/download/", views.AttachmentDownloadView.as_view(), name="issue-attachment-download"),
    path("issues/<str:issue_id>/activity/", views.ActivityListView.as_view(), name="issue-activity"),
]
