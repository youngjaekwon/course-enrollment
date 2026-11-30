from typing import TYPE_CHECKING

from rest_framework import generics
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAdminUser

if TYPE_CHECKING:
    from django.db.models import Model


class AdminAPIView[ModelT: Model](generics.GenericAPIView[ModelT]):
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAdminUser,)
