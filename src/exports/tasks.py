from typing import TYPE_CHECKING, Any, override

from celery import Task, shared_task

from applications.models import Application
from exports.models import SheetsExport, SheetsExportStatus
from exports.services import (
    UNAVAILABLE_MESSAGE,
    SheetsExportError,
    SheetsUnavailableError,
    export_to_new_worksheet,
)

if TYPE_CHECKING:
    from billiard.einfo import ExceptionInfo


class RecordSheetsExportFailure(Task[[int, list[int]], None]):
    @override
    def on_failure(
        self,
        exc: Exception,
        task_id: str,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        einfo: ExceptionInfo,
    ) -> None:
        export_id = args[0]
        error = str(exc) if isinstance(exc, SheetsExportError) else UNAVAILABLE_MESSAGE
        SheetsExport.objects.filter(pk=export_id).update(
            status=SheetsExportStatus.FAILED, error=error
        )


@shared_task(
    base=RecordSheetsExportFailure,
    autoretry_for=(SheetsUnavailableError,),
    retry_backoff=4,
    max_retries=5,
)
def write_sheets_export(export_id: int, application_ids: list[int]) -> None:
    applications_by_id = Application.objects.with_course().in_bulk(application_ids)
    applications = [applications_by_id[pk] for pk in application_ids if pk in applications_by_id]
    worksheet = export_to_new_worksheet(applications)
    SheetsExport.objects.filter(pk=export_id).update(
        status=SheetsExportStatus.SUCCEEDED,
        application_count=len(applications),
        worksheet_title=worksheet.title,
        worksheet_url=worksheet.url,
    )
