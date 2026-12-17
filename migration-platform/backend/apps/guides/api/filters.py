import django_filters
from django_filters import rest_framework as filters

from apps.guides import selectors
from apps.guides.models import Guide


class GuideFilter(filters.FilterSet):
    """پارامترهای لیست (قرارداد API). مقدار فیلترهای دسته‌ای slug است."""

    country = filters.CharFilter(field_name="country__slug")
    migration_type = filters.CharFilter(field_name="migration_type__slug")
    category = filters.CharFilter(field_name="category__slug")
    field_of_study = filters.CharFilter(field_name="fields_of_study__slug")
    education_level = filters.CharFilter(field_name="education_levels__slug")
    content_type = filters.ChoiceFilter(choices=Guide.ContentType.choices)
    q = django_filters.CharFilter(method="filter_q", label="جستجوی متنی")

    class Meta:
        model = Guide
        fields: list[str] = []

    def filter_q(self, queryset, name, value):
        return selectors.search_guides(value, queryset=queryset)
