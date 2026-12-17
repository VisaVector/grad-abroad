from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import PHONE_VALIDATOR, Profile, User
from apps.common.text import normalize_persian


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ("phone_number", "city", "bio", "preferred_language")
        read_only_fields = fields


class MeSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)
    is_email_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_email_verified",
            "date_joined",
            "profile",
        )
        read_only_fields = fields


class MeUpdateSerializer(serializers.Serializer):
    """نقش، ایمیل و وضعیت تأیید عمداً اینجا نیستند و از این مسیر قابل تغییر نیستند."""

    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    bio = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    preferred_language = serializers.ChoiceField(
        choices=Profile.Language.choices, required=False
    )

    def validate_phone_number(self, value: str) -> str:
        cleaned = normalize_persian(value).replace(" ", "").replace("-", "")
        if cleaned:
            try:
                PHONE_VALIDATOR(cleaned)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(list(exc.messages)) from exc
        return cleaned
