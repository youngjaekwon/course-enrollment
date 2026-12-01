import pytest
from django.core.management import call_command

from courses.models import Course


@pytest.mark.django_db
def test_sample_courses_fixture_loads_an_active_course_with_curriculum() -> None:
    call_command("loaddata", "sample_courses", verbosity=0)

    course = Course.objects.get(slug="django-web-development")
    assert course.is_active
    assert course.curriculum_items.count() == 4
