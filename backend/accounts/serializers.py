"""
Serializers for the accounts app.

A serializer turns Python objects <-> JSON and validates incoming data.
We keep password hashing here so views stay small.
"""

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Read-only view of a user. Never exposes the password or its hash."""

    class Meta:
        model = User
        fields = ["user_id", "display_name", "email", "role", "is_active", "is_staff"]


class RegisterSerializer(serializers.ModelSerializer):
    """
    Public registration.

    Always creates a TESTER (rules.md section 5). Any 'role' sent by the client
    is ignored on purpose - a user can never choose their own role.
    """

    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["display_name", "email", "password", "confirm_password"]

    def validate_email(self, value):
        """Reject an email that is already registered."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        """Check the two passwords match and are strong enough."""
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        # Run Django's configured password validators (length, common, numeric...).
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        """Create a TESTER with a hashed password and the next user_id."""
        validated_data.pop("confirm_password")
        password = validated_data.pop("password")
        # User.objects.create_user hashes the password and assigns the next
        # USR-xxx id. Role defaults to TESTER and is never taken from the client.
        user = User.objects.create_user(
            email=validated_data["email"],
            password=password,
            display_name=validated_data["display_name"],
        )
        return user


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """
    Admin creating a user. Unlike public registration, an ADMIN *may* set the
    role here (prd.md section 5: only an admin can choose roles).
    """

    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["display_name", "email", "role", "password", "is_active"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """
    Admin editing a user (PATCH). Password is optional; role changes are allowed
    because this whole endpoint is admin-only. The password is hashed on save.
    """

    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ["display_name", "email", "role", "is_active", "password"]

    def validate_email(self, value):
        qs = User.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)  # hash, never store plain
        instance.save()
        return instance

