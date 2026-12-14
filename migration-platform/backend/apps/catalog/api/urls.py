from django.urls import path

from apps.catalog.api import views

app_name = "catalog"

urlpatterns = [
    path("countries/", views.CountryListView.as_view(), name="country-list"),
    path("migration-types/", views.MigrationTypeListView.as_view(), name="migration-type-list"),
    path("categories/", views.CategoryListView.as_view(), name="category-list"),
    path("fields-of-study/", views.FieldOfStudyListView.as_view(), name="field-of-study-list"),
    path("education-levels/", views.EducationLevelListView.as_view(), name="education-level-list"),
]