"""
Serializers for user registration and login.
"""
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken


class RegisterSerializer(serializers.Serializer):
    """
    Handles user registration.
    Validates input, creates user, and returns JWT tokens.
    """
    username = serializers.CharField(
        max_length=150,
        help_text="Unique username for the account."
    )
    email = serializers.EmailField(
        help_text="Valid email address."
    )
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        help_text="Password (minimum 8 characters)."
    )

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
        )
        return user

    def to_representation(self, instance):
        """Return user info + JWT token after registration."""
        refresh = RefreshToken.for_user(instance)
        return {
            'id': instance.id,
            'username': instance.username,
            'token': str(refresh.access_token),
            'refresh': str(refresh),
        }


class LoginSerializer(serializers.Serializer):
    """
    Handles user login.
    Validates credentials and returns JWT tokens.
    """
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(
            username=data['username'],
            password=data['password'],
        )
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account has been disabled.")
        data['user'] = user
        return data

    def to_representation(self, instance):
        """Return JWT token + user info after login."""
        user = instance if isinstance(instance, User) else instance.get('user')
        refresh = RefreshToken.for_user(user)
        return {
            'token': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': user.id,
                'username': user.username,
            },
        }
