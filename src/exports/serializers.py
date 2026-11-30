from typing import override

from rest_framework import serializers

from applications.serializers import AdminApplicationFilterSerializer
from exports.models import SheetsExport

PERIOD_REQUIRED_MESSAGE = (
    "내보내려면 기간이 필요합니다. created_from와 created_to, "
    "또는 contact_date_from와 contact_date_to를 함께 보내세요."
)
PERIODS = (
    {"created_at__date__gte", "created_at__date__lte"},
    {"contact_date__gte", "contact_date__lte"},
)


class ExportFilterSerializer(AdminApplicationFilterSerializer):
    @override
    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        if not any(period <= attrs.keys() for period in PERIODS):
            raise serializers.ValidationError(PERIOD_REQUIRED_MESSAGE)
        return attrs


class SheetsExportSerializer(serializers.ModelSerializer[SheetsExport]):
    class Meta:
        model = SheetsExport
        fields = (
            "public_id",
            "status",
            "application_count",
            "worksheet_title",
            "worksheet_url",
            "error",
            "created_at",
        )
