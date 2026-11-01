from rest_framework import serializers

from .models import Activity, Attachment, Comment


class ActivitySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)
    actor_role = serializers.CharField(source="actor.role", read_only=True)

    class Meta:
        model = Activity
        fields = [
            "id",
            "issue",
            "actor",
            "actor_name",
            "actor_role",
            "action",
            "old_value",
            "new_value",
            "message",
            "created_at",
        ]
        read_only_fields = fields



class CommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.display_name", read_only=True)
    author_role = serializers.CharField(source="author.role", read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "issue",
            "author",
            "author_name",
            "author_role",
            "body",
            "created_at",
            "updated_at",
            "is_edited",
        ]
        read_only_fields = ["id", "issue", "author", "author_name", "author_role",
                            "created_at", "updated_at", "is_edited"]


class CommentWriteSerializer(serializers.Serializer):
    body = serializers.CharField(trim_whitespace=True, min_length=1, max_length=2000)


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.display_name", read_only=True)

    class Meta:
        model = Attachment
        fields = [
            "id",
            "issue",
            "uploaded_by",
            "uploaded_by_name",
            "original_name",
            "content_type",
            "size_bytes",
            "description",
            "created_at",
        ]
        read_only_fields = ["id", "issue", "uploaded_by", "uploaded_by_name",
                            "original_name", "content_type", "size_bytes", "created_at"]
