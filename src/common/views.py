from typing import Any, override

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core.paginator import Paginator
from django.views.generic import TemplateView


class ManagePageView(PermissionRequiredMixin, TemplateView):
    @override
    def has_permission(self) -> bool:
        return self.request.user.is_staff and super().has_permission()

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return super().get_context_data(
            **kwargs, page=Paginator([], 1).page(1), skeleton_rows=range(5)
        )
