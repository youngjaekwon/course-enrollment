from functools import partial

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from courses.models import Course, CurriculumItem
from courses.services import forget_course


@receiver([post_save, post_delete], sender=Course)
def forget_changed_course(instance: Course, **_: object) -> None:
    transaction.on_commit(partial(forget_course, instance.slug))


@receiver([post_save, post_delete], sender=CurriculumItem)
def forget_course_of_changed_curriculum(instance: CurriculumItem, **_: object) -> None:
    transaction.on_commit(partial(forget_course, instance.course.slug))
