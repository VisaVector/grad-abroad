from rest_framework import serializers

from apps.catalog.api.serializers import ReferenceSerializer
from apps.guides.models import Guide, GuideStep, Source


class GuideStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = GuideStep
        fields = ("order", "title", "description")
        read_only_fields = fields


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Source
        fields = ("title", "url", "publisher", "accessed_at")
        read_only_fields = fields


class GuideListSerializer(serializers.ModelSerializer):
    """کارت لیست: سبک و بدون متن اصلی، مراحل و منابع."""

    country = ReferenceSerializer(read_only=True)
    category = ReferenceSerializer(read_only=True)
    migration_type = ReferenceSerializer(read_only=True)

    class Meta:
        model = Guide
        fields = (
            "slug",
            "title",
            "summary",
            "country",
            "category",
            "migration_type",
            "content_type",
            "last_verified_at",
            "published_at",
        )
        read_only_fields = fields


class GuideDetailSerializer(GuideListSerializer):
    """جزئیات: همه فیلدهای لیست به‌علاوه متن، رشته‌ها، مقاطع، مراحل و منابع."""

    fields_of_study = ReferenceSerializer(many=True, read_only=True)
    education_levels = ReferenceSerializer(many=True, read_only=True)
    steps = GuideStepSerializer(many=True, read_only=True)
    sources = SourceSerializer(many=True, read_only=True)

    class Meta(GuideListSerializer.Meta):
        fields = (
            *GuideListSerializer.Meta.fields,
            "body",
            "fields_of_study",
            "education_levels",
            "steps",
            "sources",
        )
        read_only_fields = fields
