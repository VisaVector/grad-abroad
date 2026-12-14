from django.contrib import admin

from apps.catalog import services
from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType


@admin.action(description="فعال‌سازی موارد انتخاب‌شده")
def activate(modeladmin, request, queryset):
    count = services.set_active(queryset=queryset, is_active=True)
    modeladmin.message_user(request, f"{count} مورد فعال شد.")


@admin.action(description="غیرفعال‌سازی موارد انتخاب‌شده")
def deactivate(modeladmin, request, queryset):
    count = services.set_active(queryset=queryset, is_active=False)
    modeladmin.message_user(request, f"{count} مورد غیرفعال شد.")


class ReferenceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    actions = (activate, deactivate)


@admin.register(Country)
class CountryAdmin(ReferenceAdmin):
    list_display = ("name", "name_en", "iso_code", "slug", "is_active", "sort_order")
    search_fields = ("name", "name_en", "slug", "iso_code")
    prepopulated_fields = {"slug": ("name_en",)}


@admin.register(Category, EducationLevel, FieldOfStudy, MigrationType)
class SimpleReferenceAdmin(ReferenceAdmin):
    pass