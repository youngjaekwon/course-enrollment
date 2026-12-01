from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from courses.models import Category, Course, CurriculumItem
from courses.services import forget_courses


@receiver([post_save, post_delete], sender=Course)
def forget_changed_course(instance: Course, **_: object) -> None:
    slug = instance.slug
    transaction.on_commit(lambda: forget_courses([slug]), robust=True)


@receiver([post_save, post_delete], sender=CurriculumItem)
def forget_course_of_changed_curriculum(instance: CurriculumItem, **_: object) -> None:
    slug = instance.course.slug
    transaction.on_commit(lambda: forget_courses([slug]), robust=True)


@receiver(post_save, sender=Category)
def forget_courses_of_changed_category(instance: Category, **_: object) -> None:
    slugs = list(instance.courses.values_list("slug", flat=True))
    transaction.on_commit(lambda: forget_courses(slugs), robust=True)


@receiver(post_delete, sender=Course)
def delete_image_of_deleted_course(instance: Course, **_: object) -> None:
    image = instance.image
    transaction.on_commit(lambda: image.delete(save=False), robust=True)
