"""Core serializers."""
from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    """Login request serializer."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    tenant_id = serializers.CharField(required=False)


class TokenResponseSerializer(serializers.Serializer):
    """Token response serializer."""
    access_token = serializers.CharField()
    token_type = serializers.CharField(default="Bearer")
    refresh_token = serializers.CharField(required=False)


class SessionSerializer(serializers.Serializer):
    """Session info serializer."""
    jti = serializers.CharField()
    device_info = serializers.DictField(required=False)
    ip_address = serializers.CharField(required=False)
    created_at = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()
