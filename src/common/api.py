from typing import TYPE_CHECKING, ClassVar, override

from rest_framework import generics
from rest_framework.permissions import BasePermission, IsAdminUser

if TYPE_CHECKING:
    from collections.abc import Mapping

    from django.db.models import Model
    from rest_framework.request import Request
    from rest_framework.views import APIView


type PermissionsByMethod = Mapping[str, tuple[str, ...]]

SESSION_AUTH_SCHEME = "Session"


class HasRequiredPermissions(BasePermission):
    @override
    def has_permission(self, request: Request, view: APIView) -> bool:
        method = "GET" if request.method == "HEAD" else request.method
        required = getattr(view, "required_permissions", {}).get(method)
        return required is not None and request.user.has_perms(required)


class AdminAPIView[ModelT: Model](generics.GenericAPIView[ModelT]):
    permission_classes = (IsAdminUser, HasRequiredPermissions)
    required_permissions: ClassVar[PermissionsByMethod]

    @override
    def get_authenticate_header(self, request: Request) -> str:
        return SESSION_AUTH_SCHEME
