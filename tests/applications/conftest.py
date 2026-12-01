from typing import TYPE_CHECKING

import pytest
from django.db.models.signals import pre_save

from applications.models import Application

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

WRITE_BEFORE_SAVE = "write_before_save"


@pytest.fixture
def application_statuses() -> Callable[[], dict[str, str]]:
    def statuses() -> dict[str, str]:
        return dict(Application.objects.values_list("name", "status"))

    return statuses


@pytest.fixture
def write_before_save() -> Iterator[Callable[..., None]]:
    def schedule(application: Application, **fields: object) -> None:
        def write(**_: object) -> None:
            Application.objects.filter(pk=application.pk).update(**fields)

        pre_save.connect(write, sender=Application, weak=False, dispatch_uid=WRITE_BEFORE_SAVE)

    yield schedule
    pre_save.disconnect(sender=Application, dispatch_uid=WRITE_BEFORE_SAVE)
