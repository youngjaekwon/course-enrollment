from typing import Any, override

from django.http import QueryDict
from rest_framework import serializers


def without_blank_and_repeated_values(query_params: QueryDict) -> QueryDict:
    cleaned = QueryDict(mutable=True)
    for key, values in query_params.lists():
        if kept := list(dict.fromkeys(value for value in values if value.strip())):
            cleaned.setlist(key, kept)
    return cleaned


class QueryFilterSerializer(serializers.Serializer[None]):
    @override
    def to_internal_value(self, data: QueryDict) -> Any:
        return super().to_internal_value(without_blank_and_repeated_values(data))
