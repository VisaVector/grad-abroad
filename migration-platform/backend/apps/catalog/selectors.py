from django.db.models import QuerySet

from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType


def list_active_countries() -> QuerySet[Country]:
    return Country.objects.filter(is_active=True)


def list_active_migration_types() -> QuerySet[MigrationType]:
    return MigrationType.objects.filter(is_active=True)


def list_active_categories() -> QuerySet[Category]:
    return Category.objects.filter(is_active=True)


def list_active_fields_of_study() -> QuerySet[FieldOfStudy]:
    return FieldOfStudy.objects.filter(is_active=True)


def list_active_education_levels() -> QuerySet[EducationLevel]:
    return EducationLevel.objects.filter(is_active=True)