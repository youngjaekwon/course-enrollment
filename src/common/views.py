from typing import override

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.views.generic import TemplateView


class ManagePageView(PermissionRequiredMixin, TemplateView):
    @override
    def has_permission(self) -> bool:
        return self.request.user.is_staff and super().has_permission()
