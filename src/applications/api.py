from typing import TYPE_CHECKING, Any, override

from rest_framework import generics, mixins
from rest_framework.authentication import SessionAuthentication
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAdminUser
from rest_framework.throttling import ScopedRateThrottle

from applications.models import Application
from applications.schemas import (
    admin_application_detail_schema,
    admin_application_list_schema,
    application_create_schema,
)
from applications.serializers import (
    AdminApplicationFilterSerializer,
    AdminApplicationSerializer,
    ApplicationSerializer,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.db.models import QuerySet
    from rest_framework.request import Request
    from rest_framework.response import Response
    from rest_framework.views import APIView


@application_create_schema
class ApplicationCreateView(generics.CreateAPIView[Application]):
    serializer_class = ApplicationSerializer
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "application_create"


class NewestFirstTiebreakOrderingFilter(OrderingFilter):
    @override
    def get_ordering(
        self, request: Request, queryset: QuerySet[Any], view: APIView
    ) -> Sequence[str] | None:
        ordering = super().get_ordering(request, queryset, view)
        if ordering is None:
            return None
        return [*ordering, "-id"]


class AdminApplicationQueryView(generics.GenericAPIView[Application]):
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAdminUser,)
    serializer_class = AdminApplicationSerializer
    filter_backends = (SearchFilter, NewestFirstTiebreakOrderingFilter)
    search_fields = ("name", "email")
    ordering_fields = ("created_at", "contact_date", "name")
    filter_serializer_class = AdminApplicationFilterSerializer

    @override
    def get_queryset(self) -> QuerySet[Application]:
        filters = self.filter_serializer_class(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return Application.objects.with_course().filter(**filters.validated_data)


@admin_application_list_schema
class AdminApplicationListView(mixins.ListModelMixin, AdminApplicationQueryView):
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.list(request, *args, **kwargs)


@admin_application_detail_schema
class AdminApplicationDetailView(
    mixins.UpdateModelMixin, mixins.DestroyModelMixin, generics.GenericAPIView[Application]
):
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAdminUser,)
    serializer_class = AdminApplicationSerializer
    queryset = Application.objects.with_course()
    lookup_field = "public_id"

    def patch(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.partial_update(request, *args, **kwargs)

    def delete(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.destroy(request, *args, **kwargs)
