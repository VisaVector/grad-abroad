from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny

from apps.catalog import selectors
from apps.catalog.api.serializers import CountrySerializer, ReferenceSerializer

catalog_schema = extend_schema(tags=["catalog"])


class _CatalogListView(generics.ListAPIView):
    """پایه مشترک: عمومی، فقط‌خواندنی و بدون صفحه‌بندی (لیست‌ها کوتاه‌اند)."""

    permission_classes = [AllowAny]
    pagination_class = None
    filter_backends: list = []
    serializer_class = ReferenceSerializer


@catalog_schema
class CountryListView(_CatalogListView):
    serializer_class = CountrySerializer

    def get_queryset(self):
        return selectors.list_active_countries()


@catalog_schema
class MigrationTypeListView(_CatalogListView):
    def get_queryset(self):
        return selectors.list_active_migration_types()


@catalog_schema
class CategoryListView(_CatalogListView):
    def get_queryset(self):
        return selectors.list_active_categories()


@catalog_schema
class FieldOfStudyListView(_CatalogListView):
    def get_queryset(self):
        return selectors.list_active_fields_of_study()


@catalog_schema
class EducationLevelListView(_CatalogListView):
    def get_queryset(self):
        return selectors.list_active_education_levels()