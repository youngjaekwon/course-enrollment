"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.health import healthz
from config.views import component_catalog, first_manage_page

ADMIN_SITE_NAME = "아카데미 관리자"

admin.site.site_header = admin.site.site_title = admin.site.index_title = ADMIN_SITE_NAME

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
    path("manage/", first_manage_page, name="manage"),
    path("_components/", component_catalog, {"layout": "public"}, name="component-catalog"),
    path(
        "_components/manage/",
        component_catalog,
        {"layout": "manage"},
        name="component-catalog-manage",
    ),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("", include("courses.urls")),
    path("", include("applications.urls")),
    path("", include("exports.urls")),
]
