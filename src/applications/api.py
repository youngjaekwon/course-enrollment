from rest_framework import generics

from applications.models import Application
from applications.schemas import application_create_schema
from applications.serializers import ApplicationSerializer


@application_create_schema
class ApplicationCreateView(generics.CreateAPIView[Application]):
    serializer_class = ApplicationSerializer
