from typing import TYPE_CHECKING, Any, override

from django.conf import settings
from django.shortcuts import render
from django.utils import timezone

from applications.models import (
    ADDRESS_MAX_LENGTH,
    EMAIL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    ApplicationStatus,
)
from applications.serializers import ADMIN_APPLICATION_PAGE_SIZES, APPLICATION_ORDERINGS
from common.views import ManagePageView
from courses.models import Course
from courses.services import get_active_course

if TYPE_CHECKING:
    from django.http import HttpRequest, HttpResponse

HANGUL_SYLLABLE_START = ord("가")
FINAL_CONSONANT_COUNT = 28
FINALS_TAKING_RO = (0, 8)


def toward(word: str) -> str:
    final = (ord(word[-1]) - HANGUL_SYLLABLE_START) % FINAL_CONSONANT_COUNT
    return f"{word}로" if final in FINALS_TAKING_RO else f"{word}으로"


def apply_page(request: HttpRequest, slug: str, *, submitted: bool = False) -> HttpResponse:
    context = {
        "submitted": submitted,
        "course": get_active_course(slug),
        "today": timezone.localdate(),
        "max_lengths": {
            "name": NAME_MAX_LENGTH,
            "email": EMAIL_MAX_LENGTH,
            "address_detail": ADDRESS_MAX_LENGTH,
        },
        "contact_email": settings.CONTACT_EMAIL,
        "contact_phone": settings.CONTACT_PHONE,
    }
    return render(request, "applications/apply.html", context)


class ApplicationListPageView(ManagePageView):
    template_name = "applications/list.html"
    permission_required = ("applications.view_application",)

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        (_, default_ordering_label), *other_orderings = APPLICATION_ORDERINGS
        default_page_size, *other_page_sizes = ADMIN_APPLICATION_PAGE_SIZES
        return super().get_context_data(
            **kwargs,
            statuses=ApplicationStatus.choices,
            status_targets=[(value, toward(label)) for value, label in ApplicationStatus.choices],
            courses=Course.objects.order_by("title"),
            orderings=[("", default_ordering_label), *other_orderings],
            page_sizes=[("", default_page_size), *((size, size) for size in other_page_sizes)],
        )
