from typing import TYPE_CHECKING

import pytest

from applications.models import Application

if TYPE_CHECKING:
    from collections.abc import Callable


@pytest.fixture
def application_statuses() -> Callable[[], dict[str, str]]:
    def statuses() -> dict[str, str]:
        return dict(Application.objects.values_list("name", "status"))

    return statuses
