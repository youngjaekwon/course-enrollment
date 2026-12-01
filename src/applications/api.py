from typing import TYPE_CHECKING, ClassVar, override

from rest_framework import generics, mixins, status
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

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
    ADMIN_APPLICATION_PAGE_SIZES,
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
    from django.db.models import QuerySet
    from rest_framework.request import Request
    from rest_framework.views import APIView

    from common.api import PermissionsByMethod


class ApplicationCreateThrottle(SimpleRateThrottle):
    scope = "application_create"
    num_requests: int
    duration: int

    @override
    def allow_request(self, request: Request, view: APIView) -> bool:
        self.now = self.timer()
        window = int(self.now // self.duration)
        key = f"throttle_{self.scope}_{self.get_ident(request)}_{window}"
        self.cache.add(key, 0, self.duration)
        return self.cache.incr(key) <= self.num_requests

    @override
    def wait(self) -> float:
        return self.duration - self.now % self.duration


@application_create_schema
class ApplicationCreateView(generics.CreateAPIView[Application]):
    serializer_class = ApplicationSerializer
    throttle_classes = (ApplicationCreateThrottle,)


class AdminApplicationPagination(PageSizeChoicesPagination):
    page_size = ADMIN_APPLICATION_PAGE_SIZES[0]
    page_size_choices = ADMIN_APPLICATION_PAGE_SIZES


class AdminApplicationQueryView(AdminAPIView[Application]):
    serializer_class = AdminApplicationSerializer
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
        return filters.applications()


@admin_application_list_schema
class AdminApplicationListView(mixins.ListModelMixin, AdminApplicationQueryView):
    pagination_class = AdminApplicationPagination

    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.list(request, *args, **kwargs)


@admin_application_status_counts_schema
class AdminApplicationStatusCountsView(AdminApplicationQueryView):
    filter_serializer_class = AdminApplicationCountFilterSerializer

    def get(self, _request: Request) -> Response:
        by_status = count_by_status(self.get_queryset())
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
