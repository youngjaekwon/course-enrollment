import csv
import io
from typing import TYPE_CHECKING
from unittest.mock import ANY

import pytest
from django.urls import reverse

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client

    from applications.models import Application
    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
CSV_URL = reverse("exports:api-csv")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
HEADER = [
    "접수 시각",
    "교육",
    "이름",
    "전화번호",
    "이메일",
    "우편번호",
    "주소",
    "상세 주소",
    "연락 가능 날짜",
    "상태",
    "관리자 메모",
]


@pytest.mark.django_db
def test_filtered_applications_are_written_to_new_tab_as_plain_text(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", name="=1+1", status="REVIEWING", admin_memo="메모")
    make_application(course, "b@example.com", name="이영희", status="REVIEWING")
    make_application(course, "c@example.com", name="박민수", status="RECEIVED")

    staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}&status=REVIEWING&ordering=name")

    [worksheet] = google_sheet.worksheets
    assert worksheet.title.startswith("신청 ")
    assert worksheet.size == (3, len(HEADER))
    assert worksheet.value_input_option == "RAW"
    assert google_sheet.connected_as == google_sheet.service_account_email
    assert google_sheet.scopes == ["https://www.googleapis.com/auth/spreadsheets"]
    assert google_sheet.timeout is not None
    assert worksheet.rows == [
        HEADER,
        [
            ANY,
            "파이썬 입문",
            "=1+1",
            "010-1234-5678",
            "a@example.com",
            "06236",
            ANY,
            "",
            "2026-12-15",
            "확인중",
            "메모",
        ],
        [
            ANY,
            "파이썬 입문",
            "이영희",
            "010-1234-5678",
            "b@example.com",
            "06236",
            ANY,
            "",
            "2026-12-15",
            "확인중",
            "",
        ],
    ]


@pytest.mark.django_db
def test_formula_like_values_are_kept_as_text_in_csv(
    staff_client: Client, course: Course, make_application: Callable[..., Application]
) -> None:
    names = ["=1+1", "+82 10", "-1", "@SUM(A1)", "\t=1", "\r=1", "홍길동"]
    for index, name in enumerate(names):
        make_application(course, f"{index}@example.com", name=name, admin_memo=name)

    response = staff_client.get(f"{CSV_URL}?{DECEMBER_CONTACTS}")

    rows = list(csv.reader(io.StringIO(response.content.decode().removeprefix("\ufeff"))))
    name_and_memo = {(row[2], row[10]) for row in rows[1:]}
    expected = {"'=1+1", "'+82 10", "'-1", "'@SUM(A1)", "'\t=1", "'\r=1", "홍길동"}
    assert name_and_memo == {(value, value) for value in expected}
