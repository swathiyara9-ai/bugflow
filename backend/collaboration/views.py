import os

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from issues.views import _scoped_queryset
from .models import Activity, Attachment, Comment
from .serializers import AttachmentSerializer, CommentSerializer, CommentWriteSerializer
from .services import log_activity, validate_attachment


def _safe_remove(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


class CommentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        qs = issue.comments.select_related("author").order_by("created_at")
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        if page is not None:
            serializer = CommentSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = CommentSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request, issue_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        serializer = CommentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        body = serializer.validated_data["body"]
        with transaction.atomic():
            comment = Comment.objects.create(issue=issue, author=request.user, body=body)
            log_activity(issue, request.user, "COMMENT_ADDED", "Comment added")
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, issue_id, comment_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        comment = get_object_or_404(Comment, pk=comment_id, issue=issue)
        return issue, comment

    def patch(self, request, issue_id, comment_id):
        issue, comment = self._get(request, issue_id, comment_id)
        if comment.author_id != request.user.user_id:
            return Response({"detail": "You can only edit your own comments."},
                            status=status.HTTP_403_FORBIDDEN)
        serializer = CommentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment.body = serializer.validated_data["body"]
        comment.is_edited = True
        comment.save(update_fields=["body", "is_edited", "updated_at"])
        return Response(CommentSerializer(comment).data, status=status.HTTP_200_OK)

    def delete(self, request, issue_id, comment_id):
        issue, comment = self._get(request, issue_id, comment_id)
        if comment.author_id != request.user.user_id and request.user.role not in ("ADMIN", "PROJECT_MANAGER"):
            return Response({"detail": "You can only delete your own comments."},
                            status=status.HTTP_403_FORBIDDEN)
        with transaction.atomic():
            comment.delete()
            log_activity(issue, request.user, "COMMENT_DELETED", "Comment deleted")
        return Response(status=status.HTTP_204_NO_CONTENT)


class AttachmentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        qs = issue.attachments.order_by("created_at")
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        if page is not None:
            serializer = AttachmentSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = AttachmentSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request, issue_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        uploaded = request.FILES.get("file")
        description = (request.data.get("description") or "").strip()
        if len(description) > 200:
            return Response({"description": ["Ensure this field has no more than 200 characters."]},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            info = validate_attachment(uploaded, issue=issue)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        saved_path = None
        try:
            with transaction.atomic():
                attachment = Attachment(
                    issue=issue,
                    uploaded_by=request.user,
                    original_name=info["original_name"],
                    content_type=info["content_type"],
                    size_bytes=info["size_bytes"],
                    description=description,
                )
                attachment.file = uploaded
                attachment.save()
                saved_path = attachment.file.path if attachment.file else None
                log_activity(issue, request.user, "ATTACHMENT_ADDED",
                             "Attachment added: " + info["original_name"])
        except Exception:
            if saved_path and os.path.exists(saved_path):
                try:
                    os.remove(saved_path)
                except OSError:
                    pass
            raise
        return Response(AttachmentSerializer(attachment).data,
                        status=status.HTTP_201_CREATED)


class AttachmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, issue_id, attachment_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        attachment = get_object_or_404(Attachment, pk=attachment_id, issue=issue)
        if (attachment.uploaded_by_id != request.user.user_id
                and request.user.role not in ("ADMIN", "PROJECT_MANAGER")):
            return Response({"detail": "You can only delete your own attachments."},
                            status=status.HTTP_403_FORBIDDEN)
        file_path = attachment.file.path if attachment.file else None
        with transaction.atomic():
            attachment.delete()
            log_activity(issue, request.user, "ATTACHMENT_REMOVED",
                         "Attachment removed: " + attachment.original_name)
        _safe_remove(file_path)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AttachmentDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id, attachment_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        attachment = get_object_or_404(Attachment, pk=attachment_id, issue=issue)
        file_path = attachment.file.path
        if not os.path.exists(file_path):
            return Response({"detail": "File not found."}, status=status.HTTP_404_NOT_FOUND)
        with open(file_path, "rb") as fh:
            data = fh.read()
        response = HttpResponse(data, content_type=attachment.content_type)
        response["Content-Disposition"] = 'attachment; filename="' + attachment.original_name + '"'
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ActivityListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)
        qs = issue.activities.select_related("actor").order_by("-created_at")
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        if page is not None:
            from .serializers import ActivitySerializer
            serializer = ActivitySerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        from .serializers import ActivitySerializer
        serializer = ActivitySerializer(qs, many=True)
        return Response(serializer.data)

        return Response(AttachmentSerializer(attachment).data, status=status.HTTP_201_CREATED)
