import pytest

from courses.models import Course


def create_course(title: str) -> Course:
    return Course.objects.create(title=title, summary="소개", description="설명")


@pytest.mark.django_db
def test_slug_is_made_from_korean_title() -> None:
    course = create_course("Django로 시작하는 웹 개발")

    assert course.slug == "django로-시작하는-웹-개발"


@pytest.mark.django_db
def test_courses_with_same_title_get_numbered_slugs() -> None:
    slugs = [create_course("파이썬 입문").slug for _ in range(3)]

    assert slugs == ["파이썬-입문", "파이썬-입문-2", "파이썬-입문-3"]


@pytest.mark.django_db
def test_numbered_slug_stays_within_max_length() -> None:
    long_title = "가" * 100
    create_course(long_title)

    second = create_course(long_title)

    assert second.slug == "가" * 98 + "-2"


@pytest.mark.django_db
def test_editing_title_keeps_existing_slug() -> None:
    course = create_course("파이썬 입문")

    course.title = "파이썬 중급"
    course.save()

    course.refresh_from_db()
    assert course.slug == "파이썬-입문"


@pytest.mark.django_db
def test_curriculum_is_ordered_by_order() -> None:
    course = create_course("파이썬 입문")
    course.curriculum_items.create(order=2, title="함수")
    course.curriculum_items.create(order=1, title="변수")

    assert [item.title for item in course.curriculum_items.all()] == ["변수", "함수"]
