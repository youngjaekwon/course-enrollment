from typing import TYPE_CHECKING, Any, override

from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination

if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.views import APIView


class PageSizeChoicesPagination(PageNumberPagination):
    page_size_query_param = "page_size"
    page_size_choices: tuple[int, ...] = ()

    @override
    def get_page_size(self, request: Request) -> int | None:
        requested = request.query_params.get(self.page_size_query_param)
        if not requested:
            return self.page_size
        choices = [str(choice) for choice in self.page_size_choices]
        if requested not in choices:
            message = f"페이지 크기는 {', '.join(choices)} 중 하나여야 합니다."
            raise ValidationError({self.page_size_query_param: [message]})
        return int(requested)

    @override
    def get_schema_operation_parameters(self, view: APIView) -> list[dict[str, Any]]:
        parameters = super().get_schema_operation_parameters(view)
        for parameter in parameters:
            if parameter["name"] == self.page_size_query_param:
                parameter["description"] = f"한 페이지의 개수입니다. 기본은 {self.page_size}입니다."
                parameter["schema"]["enum"] = list(self.page_size_choices)
        return parameters
