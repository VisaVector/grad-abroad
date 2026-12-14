from rest_framework import serializers


class ReferenceSerializer(serializers.Serializer):
    """نمایش سبک داده‌های مرجع. guides هم برای فیلدهای تو در تو از این استفاده می‌کند."""

    slug = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)


class CountrySerializer(ReferenceSerializer):
    name_en = serializers.CharField(read_only=True)
    iso_code = serializers.CharField(read_only=True)