import pytest

from courses.models import Course


@pytest.fixture
def course() -> Course:
    return Course.objects.create(title="파이썬 입문", summary="요약", description="설명")
