from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts import services

from .me_serializers import MeSerializer, MeUpdateSerializer


@extend_schema_view(
    get=extend_schema(tags=["accounts"], responses=MeSerializer),
    patch=extend_schema(tags=["accounts"], request=MeUpdateSerializer, responses=MeSerializer),
)
class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        services.ensure_profile(user=request.user)
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        serializer = MeUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        services.update_profile(
            user=request.user,
            data=serializer.validated_data,
        )

        # پاک‌سازی داده‌های cache‌شده و بارگذاری مجدد اطلاعات کاربر
        request.user.refresh_from_db()

        return Response(MeSerializer(request.user).data)