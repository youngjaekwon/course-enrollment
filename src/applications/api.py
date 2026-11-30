from rest_framework import generics
from rest_framework.throttling import ScopedRateThrottle

from applications.models import Application
from applications.schemas import application_create_schema
from applications.serializers import ApplicationSerializer


@application_create_schema
class ApplicationCreateView(generics.CreateAPIView[Application]):
    serializer_class = ApplicationSerializer
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "application_create"
