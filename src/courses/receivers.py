from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from courses.models import Course, CurriculumItem
from courses.services import forget_course


@receiver([post_save, post_delete], sender=Course)
def forget_changed_course(instance: Course, **_: object) -> None:
    slug = instance.slug
    transaction.on_commit(lambda: forget_course(slug), robust=True)


@receiver([post_save, post_delete], sender=CurriculumItem)
def forget_course_of_changed_curriculum(instance: CurriculumItem, **_: object) -> None:
    slug = instance.course.slug
    transaction.on_commit(lambda: forget_course(slug), robust=True)


@receiver(post_delete, sender=Course)
def delete_image_of_deleted_course(instance: Course, **_: object) -> None:
    image = instance.image
    transaction.on_commit(lambda: image.delete(save=False), robust=True)
