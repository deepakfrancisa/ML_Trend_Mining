from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["name", "designation", "institution", "email", "password", "confirm_password"]

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        try:
            password_validation.validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, role=User.Role.USER, **validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "designation", "institution", "email", "role", "created_at"]
        read_only_fields = fields


class UserLoginTokenSerializer(TokenObtainPairSerializer):
    """Login for normal researcher accounts only (role=user)."""

    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        data = super().validate(attrs)
        if self.user.role != User.Role.USER:
            raise serializers.ValidationError("This account is not a researcher account. Use the admin login instead.")
        data["user"] = UserSerializer(self.user).data
        return data


class AdminLoginTokenSerializer(TokenObtainPairSerializer):
    """Login for admin accounts only (role=admin)."""

    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        data = super().validate(attrs)
        if self.user.role != User.Role.ADMIN:
            raise serializers.ValidationError("This account does not have admin access.")
        data["user"] = UserSerializer(self.user).data
        return data
