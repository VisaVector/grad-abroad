from django.urls import path

from apps.guides.api import views

app_name = "guides"

urlpatterns = [
    path("", views.GuideListView.as_view(), name="guide-list"),
    path("<slug:slug>/", views.GuideDetailView.as_view(), name="guide-detail"),
]
