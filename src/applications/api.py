from typing import TYPE_CHECKING, Any, ClassVar, override

from rest_framework import generics, mixins, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from applications.models import Application, count_by_status
from applications.schemas import (
    admin_application_bulk_delete_schema,
    admin_application_bulk_status_schema,
    admin_application_detail_schema,
    admin_application_list_schema,
    admin_application_status_counts_schema,
    application_create_schema,
)
from applications.serializers import (
    AdminApplicationBulkStatusSerializer,
    AdminApplicationCountFilterSerializer,
    AdminApplicationFilterSerializer,
    AdminApplicationSelectionSerializer,
    AdminApplicationSerializer,
    ApplicationSerializer,
)
from common.api import AdminAPIView
from common.pagination import PageSizeChoicesPagination

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.db.models import QuerySet
    from rest_framework.request import Request
    from rest_framework.views import APIView

    from common.api import PermissionsByMethod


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


class AdminApplicationPagination(PageSizeChoicesPagination):
    page_size_choices = (20, 50)


class AdminApplicationQueryView(AdminAPIView[Application]):
    serializer_class = AdminApplicationSerializer
    filter_backends = (SearchFilter, NewestFirstTiebreakOrderingFilter)
    search_fields = ("name", "email", "phone")
    ordering_fields = ("created_at", "contact_date", "name")
    required_permissions: ClassVar[PermissionsByMethod] = {
        "GET": ("applications.view_application",)
    }
    filter_serializer_class: type[AdminApplicationCountFilterSerializer] = (
        AdminApplicationFilterSerializer
    )

    @override
    def get_queryset(self) -> QuerySet[Application]:
        filters = self.filter_serializer_class(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return Application.objects.with_course().filter(**filters.validated_data)


@admin_application_list_schema
class AdminApplicationListView(mixins.ListModelMixin, AdminApplicationQueryView):
    pagination_class = AdminApplicationPagination

    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.list(request, *args, **kwargs)


@admin_application_status_counts_schema
class AdminApplicationStatusCountsView(AdminApplicationQueryView):
    filter_serializer_class = AdminApplicationCountFilterSerializer

    def get(self, _request: Request) -> Response:
        by_status = count_by_status(self.filter_queryset(self.get_queryset()))
        return Response({"total": sum(by_status.values()), **by_status})


@admin_application_bulk_status_schema
class AdminApplicationBulkStatusView(AdminAPIView[Application]):
    required_permissions: ClassVar[PermissionsByMethod] = {
        "POST": ("applications.change_application",)
    }

    def post(self, request: Request) -> Response:
        selection = AdminApplicationBulkStatusSerializer(data=request.data)
        selection.is_valid(raise_exception=True)
        selection.change_status()
        return Response(status=status.HTTP_204_NO_CONTENT)


@admin_application_bulk_delete_schema
class AdminApplicationBulkDeleteView(AdminAPIView[Application]):
    required_permissions: ClassVar[PermissionsByMethod] = {
        "POST": ("applications.delete_application",)
    }

    def post(self, request: Request) -> Response:
        selection = AdminApplicationSelectionSerializer(data=request.data)
        selection.is_valid(raise_exception=True)
        selection.delete_selected()
        return Response(status=status.HTTP_204_NO_CONTENT)


@admin_application_detail_schema
class AdminApplicationDetailView(
    mixins.UpdateModelMixin, mixins.DestroyModelMixin, AdminAPIView[Application]
):
    serializer_class = AdminApplicationSerializer
    queryset = Application.objects.with_course()
    lookup_field = "public_id"
    required_permissions: ClassVar[PermissionsByMethod] = {
        "PATCH": ("applications.change_application",),
        "DELETE": ("applications.delete_application",),
    }

    def patch(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.partial_update(request, *args, **kwargs)

    def delete(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.destroy(request, *args, **kwargs)
