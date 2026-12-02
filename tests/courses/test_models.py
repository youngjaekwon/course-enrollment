from io import BytesIO
from typing import TYPE_CHECKING

import pytest
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import ExifTags, Image, ImageCms

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from pytest_django import DjangoCaptureOnCommitCallbacks

    from courses.models import Course


def variant_images(course: Course) -> list[Image.Image]:
    images: list[Image.Image] = []
    for _, name in course.image_variants:
        with Image.open(course.image.storage.path(name)) as variant:
            variant.load()
            images.append(variant)
    return images


def photo_taken_sideways() -> ContentFile[bytes]:
    photo = Image.new("RGB", (1000, 640), "white")
    photo.paste("black", (500, 0, 1000, 640))
    exif = Image.Exif()
    exif[ExifTags.Base.Orientation] = 6
    exif[ExifTags.Base.Make] = "Phone"
    buffer = BytesIO()
    photo.save(buffer, "JPEG", exif=exif)
    return ContentFile(buffer.getvalue())


def brightness(image: Image.Image, x: int, y: int) -> int:
    value = image.convert("L").getpixel((x, y))
    assert isinstance(value, int)
    return value


@pytest.mark.django_db
def test_slug_is_made_from_korean_title(make_course: Callable[..., Course]) -> None:
    course = make_course("Django로 시작하는 웹 개발")

    assert course.slug == "django로-시작하는-웹-개발"


@pytest.mark.django_db
def test_courses_with_same_title_get_numbered_slugs(make_course: Callable[..., Course]) -> None:
    slugs = [make_course("파이썬 입문").slug for _ in range(3)]

    assert slugs == ["파이썬-입문", "파이썬-입문-2", "파이썬-입문-3"]


@pytest.mark.django_db
def test_numbered_slug_stays_within_max_length(make_course: Callable[..., Course]) -> None:
    long_title = "가" * 100
    make_course(long_title)

    second = make_course(long_title)

    assert second.slug == "가" * 98 + "-2"


@pytest.mark.django_db
def test_editing_title_keeps_existing_slug(make_course: Callable[..., Course]) -> None:
    course = make_course("파이썬 입문")

    course.title = "파이썬 중급"
    course.save()

    course.refresh_from_db()
    assert course.slug == "파이썬-입문"


@pytest.mark.django_db
@pytest.mark.usefixtures("media_root")
def test_large_image_is_cropped_to_16_9_at_each_width(
    course: Course, image_file: Callable[..., ContentFile[bytes]]
) -> None:
    course.image.save("photo.jpg", image_file((4000, 3000)))

    sizes = [variant.size for variant in variant_images(course)]
    assert sizes == [(480, 270), (960, 540), (1280, 720)]


@pytest.mark.django_db
@pytest.mark.usefixtures("media_root")
def test_image_narrower_than_largest_width_is_not_enlarged(
    course: Course, image_file: Callable[..., ContentFile[bytes]]
) -> None:
    course.image.save("photo.jpg", image_file((800, 600)))

    sizes = [variant.size for variant in variant_images(course)]
    assert sizes == [(480, 270), (800, 450)]


@pytest.mark.django_db
@pytest.mark.usefixtures("media_root")
def test_rotated_photo_is_resized_upright_without_exif(course: Course) -> None:
    course.image.save("photo.jpg", photo_taken_sideways())

    variants = variant_images(course)
    assert [variant.size for variant in variants] == [(480, 270), (640, 360)]
    largest = variants[-1]
    assert brightness(largest, 0, 0) > 200
    assert brightness(largest, 0, largest.height - 1) < 50
    assert not any(variant.getexif() for variant in variants)


@pytest.mark.django_db
@pytest.mark.usefixtures("media_root")
def test_transparent_image_keeps_transparency(
    course: Course, image_file: Callable[..., ContentFile[bytes]]
) -> None:
    course.image.save("logo.png", image_file((600, 300), "PNG", mode="RGBA"))

    variants = variant_images(course)
    assert [(variant.format, variant.mode) for variant in variants] == [("PNG", "RGBA")] * 2


@pytest.mark.django_db
@pytest.mark.usefixtures("media_root")
def test_color_profile_is_kept_in_resized_images(
    course: Course, image_file: Callable[..., ContentFile[bytes]]
) -> None:
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()

    course.image.save("photo.jpg", image_file((1600, 900), icc_profile=profile))

    profiles = [variant.info.get("icc_profile") for variant in variant_images(course)]
    assert profiles == [profile] * 3


@pytest.mark.django_db
def test_editing_other_fields_keeps_image_files(
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        course_with_image.title = "파이썬 중급"
        course_with_image.save()

    assert all(path.is_file() for path in stored_image_paths(course_with_image))


@pytest.mark.django_db
def test_replacing_image_deletes_previous_original_and_variants(
    course_with_image: Course,
    image_file: Callable[..., ContentFile[bytes]],
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    previous_images = stored_image_paths(course_with_image)

    with django_capture_on_commit_callbacks(execute=True):
        course_with_image.image.save("new-cover.png", image_file((1600, 900), "PNG"))

    assert len(previous_images) == 4
    assert not any(path.exists() for path in previous_images)
    assert all(path.is_file() for path in stored_image_paths(course_with_image))


@pytest.mark.django_db
def test_cleared_image_files_are_kept_when_save_is_rolled_back(
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    previous_images = stored_image_paths(course_with_image)

    with django_capture_on_commit_callbacks(execute=True), transaction.atomic():
        course_with_image.image = ""
        course_with_image.save()
        transaction.set_rollback(True)

    assert all(path.is_file() for path in previous_images)
