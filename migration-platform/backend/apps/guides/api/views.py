from django.core.exceptions import ObjectDoesNotExist
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny

from apps.guides import selectors
from apps.guides.api.filters import GuideFilter
from apps.guides.api.serializers import GuideDetailSerializer, GuideListSerializer


@extend_schema(
    tags=["guides"],
    summary="لیست راهنماهای منتشرشده",
    description=(
        "فیلتر با slug دسته‌ها، جستجوی متنی با `q` (تطبیق پیشوندی، نرمال‌سازی فارسی) و "
        "مرتب‌سازی با `ordering`. اگر `ordering` نباشد: با `q` بر اساس ارتباط و بدون آن "
        "تازه‌ترین انتشار اول."
    ),
)
class GuideListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = GuideListSerializer
    # ترتیب مهم است: اول فیلتر/جستجو (rank)، بعد ordering کاربر در صورت وجود
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = GuideFilter
    ordering_fields = ["published_at", "last_verified_at", "title"]
    # عمداً `ordering` پیش‌فرض نداریم تا ترتیب rank جستجو بازنویسی نشود

    def get_queryset(self):
        return selectors.list_published_guides()


@extend_schema(
    tags=["guides"],
    summary="جزئیات یک راهنما",
    parameters=[OpenApiParameter("slug", str, OpenApiParameter.PATH)],
)
class GuideDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = GuideDetailSerializer

    def get_object(self):
        try:
            return selectors.get_published_guide(self.kwargs["slug"])
        except ObjectDoesNotExist as exc:
            raise NotFound("راهنما یافت نشد.") from exc
