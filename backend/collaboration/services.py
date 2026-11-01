"""
Collaboration services: activity logging and attachment validation.
"""

import os

CONTENT_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "pdf": "application/pdf",
    "txt": "text/plain",
    "log": "text/plain",
}

ALLOWED_EXTENSIONS = set(CONTENT_TYPES.keys())
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
MAX_ATTACHMENTS_PER_ISSUE = 10


def log_activity(issue, actor, action, message, old=None, new=None):
    """Write one activity row. Called inside the same transaction as the change."""
    from .models import Activity

    return Activity.objects.create(
        issue=issue,
        actor=actor,
        action=action,
        old_value=old,
        new_value=new,
        message=message,
    )


def _sanitize_name(name):
    """Drop path parts and control characters, limit to 150 chars."""
    if not name:
        return "file"
    # Normalize separators and strip any directory components.
    name = name.replace("\\", "/")
    name = os.path.basename(name)
    # Drop control characters.
    cleaned = "".join(ch for ch in name if ord(ch) >= 32)
    cleaned = cleaned.strip()
    if not cleaned:
        cleaned = "file"
    if len(cleaned) > 150:
        cleaned = cleaned[:150]
    return cleaned


def validate_attachment(file, issue=None):
    """
    Validate an uploaded file. Returns a dict with sanitized original name,
    whitelisted content type and size. Raises ValueError on any failure.
    """
    if file is None or not getattr(file, "name", None):
        raise ValueError("No file was provided.")

    original_name = _sanitize_name(file.name)
    ext = os.path.splitext(original_name)[1].lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("File type is not allowed.")

    # Size check.
    size = getattr(file, "size", None)
    if size is None:
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
    if size > MAX_ATTACHMENT_BYTES:
        raise ValueError("File is too large (max 5 MB).")

    # Per-issue count check.
    if issue is not None:
        from .models import Attachment

        if Attachment.objects.filter(issue=issue).count() >= MAX_ATTACHMENTS_PER_ISSUE:
            raise ValueError("Maximum of 10 attachments per issue.")

    # Signature check.
    file.seek(0)
    head = file.read(8)
    file.seek(0)
    if ext == "png":
        if not head.startswith(b"\x89PNG"):
            raise ValueError("File content does not match its extension.")
    elif ext in ("jpg", "jpeg"):
        if not head.startswith(b"\xff\xd8\xff"):
            raise ValueError("File content does not match its extension.")
    elif ext == "pdf":
        if not head.startswith(b"%PDF-"):
            raise ValueError("File content does not match its extension.")
    elif ext in ("txt", "log"):
        file.seek(0)
        data = file.read()
        file.seek(0)
        if b"\x00" in data:
            raise ValueError("File content does not match its extension.")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("File content does not match its extension.")

    content_type = CONTENT_TYPES[ext]
    return {
        "original_name": original_name,
        "content_type": content_type,
        "size_bytes": int(size),
    }
