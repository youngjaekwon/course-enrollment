import colorsys
import datetime as dt
import io
import itertools
from pathlib import Path
from typing import TYPE_CHECKING, cast, override

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F
from django.db.models.functions import Coalesce
from django.utils import timezone
from faker import Faker
from PIL import Image, ImageDraw, ImageFont

from applications.models import NAME_MAX_LENGTH, Application, ApplicationStatus
from courses.models import (
    Category,
    Course,
    CourseLevel,
    CurriculumItem,
    DeliveryMode,
    slugify_title,
)

if TYPE_CHECKING:
    import random

    from django.core.management.base import CommandParser

type Fields = dict[str, object]

DEFAULT_COURSES = 160
DEFAULT_APPLICATIONS = 5000
BATCH_SIZE = 1000
COUNT_SPREAD = 0.1
TOPICS = {
    "프로그래밍": ("파이썬", "자바스크립트", "Django", "React", "Go", "Kotlin"),
    "데이터": ("SQL", "데이터 분석", "머신러닝", "Pandas", "통계", "데이터 시각화"),
    "디자인": ("Figma", "UX 리서치", "UI 디자인", "타이포그래피", "브랜딩", "모션 그래픽"),
    "마케팅": ("퍼포먼스 마케팅", "콘텐츠 마케팅", "SEO", "그로스 해킹", "카피라이팅", "SNS 운영"),
    "경영": ("프로젝트 관리", "재무제표 읽기", "창업", "리더십", "협상", "OKR"),
    "외국어": ("비즈니스 영어", "영어 회화", "일본어", "중국어", "영어 이메일", "영어 발표"),
}
TITLE_SUFFIXES = (
    "입문",
    "기초",
    "실무 프로젝트",
    "완성 과정",
    "집중 과정",
    "심화",
    "한 달 완성",
    "주말반",
)
SUMMARIES = (
    "{topic} 기본 개념부터 실무에서 쓰는 방법까지 차례로 익힙니다.",
    "현업 강사와 함께 {topic} 과제를 직접 풀어 봅니다.",
    "처음 시작하는 분도 따라올 수 있게 만든 {topic} 과정입니다.",
)
DESCRIPTION_BODIES = (
    "매 회차 실습이 있고, 마지막 회차에는 각자 만든 결과물을 발표합니다.",
    "수업은 이론 30분, 실습 90분으로 진행합니다. 출석 80% 이상이면 수료증을 드립니다.",
    "노트북을 준비해 주세요. 필요한 프로그램은 첫 회차에 함께 설치합니다.",
)
CURRICULUM_STEPS = (
    "오리엔테이션",
    "핵심 개념",
    "도구와 환경 준비",
    "기본 실습",
    "사례 분석",
    "팀 과제",
    "중간 점검",
    "심화 실습",
    "피드백과 개선",
    "최종 발표",
)
CURRICULUM_DESCRIPTIONS = ("", "실습 위주로 진행합니다.", "과제를 함께 풀어 봅니다.")
CURRICULUM_SIZES = (4, 0, 20, 5, 3, 6, 4, 7, 5, 8)
APPLICATION_DEMANDS = (40, 0, 0.5, 3, 2, 4, 1, 5, 2, 3)
LEVELS = CourseLevel.values
DELIVERY_MODES = DeliveryMode.values
IMAGE_SIZE = (1280, 720)
COVER_SATURATION = 0.6
COVER_BRIGHTNESS = 0.45
TITLE_FONT = Path(__file__).resolve().parents[1] / "fonts" / "NotoSansKR-Bold.otf"
TITLE_FONT_SIZE = 80
TITLE_MAX_WIDTH = IMAGE_SIZE[0] * 0.8
RECRUITING_DAYS = (0, 150)
CLOSED_DAYS = (1, 60)
INACTIVE_SHARE = 0.03
CLOSED_SHARE = 0.05
STATUS_WEIGHTS = {
    ApplicationStatus.RECEIVED: 4,
    ApplicationStatus.REVIEWING: 2,
    ApplicationStatus.COMPLETED: 3,
    ApplicationStatus.CANCELED: 1,
}
MEAN_DAYS_AGO = 25
MAX_DAYS_AGO = 180
CONTACT_WITHIN_DAYS = 14
REMINDER_TIME = dt.time(8)
MEMO_LINES = (
    "전화 연결 안 됨, 내일 다시 연락",
    "문자로 일정 안내함",
    "결제 방법 문의함",
    "노트북 대여 요청",
    "동료 두 명과 함께 신청 예정",
    "주차 가능 여부 문의",
)
MEMO_LINE_COUNTS = (0, 1, 3)
MEMO_LINE_WEIGHTS = (8, 1, 1)
LONG_NAME = ("Wolfeschlegelsteinhausenbergerdorff" * 2)[:NAME_MAX_LENGTH]


def schedule(deadline: dt.date, start: dt.date | None = None, end: dt.date | None = None) -> Fields:
    start = start or deadline + dt.timedelta(days=7)
    end = end or start + dt.timedelta(days=27)
    return {"recruitment_deadline": deadline, "start_date": start, "end_date": end}


def cover_image(index: int, title: str, rng: random.Random) -> ContentFile[bytes]:
    hue = rng.random()
    color = colorsys.hsv_to_rgb(hue, COVER_SATURATION, COVER_BRIGHTNESS)
    image = Image.new("RGB", IMAGE_SIZE, tuple(round(channel * 255) for channel in color))
    font = ImageFont.truetype(TITLE_FONT, TITLE_FONT_SIZE)
    fitted_size = min(
        TITLE_FONT_SIZE, int(TITLE_FONT_SIZE * TITLE_MAX_WIDTH / font.getlength(title))
    )
    center = (IMAGE_SIZE[0] / 2, IMAGE_SIZE[1] / 2)
    ImageDraw.Draw(image).text(
        center, title, fill="white", font=font.font_variant(size=fitted_size), anchor="mm"
    )
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return ContentFile(buffer.getvalue(), name=f"dummy-{index}.png")


def regular_course(
    index: int, category: Category, title_part: tuple[str, str], today: dt.date, rng: random.Random
) -> Fields:
    topic, suffix = title_part
    title = f"{topic} {suffix}"
    summary = rng.choice(SUMMARIES).format(topic=topic)
    deadline = today + dt.timedelta(days=rng.randint(*RECRUITING_DAYS))
    start = deadline + dt.timedelta(days=rng.randint(1, 14))
    return {
        "title": title,
        "summary": summary,
        "description": f"{summary}\n\n{rng.choice(DESCRIPTION_BODIES)}",
        "category": category,
        "level": LEVELS[index % len(LEVELS)],
        "delivery_mode": DELIVERY_MODES[index // len(LEVELS) % len(DELIVERY_MODES)],
        "image": cover_image(index, title, rng),
        **schedule(deadline, start=start, end=start + dt.timedelta(days=rng.randint(0, 60))),
    }


def around(target: int, rng: random.Random) -> int:
    return rng.randint(round(target * (1 - COUNT_SPREAD)), round(target * (1 + COUNT_SPREAD)))


def regular_state(today: dt.date, rng: random.Random) -> Fields:
    roll = rng.random()
    if roll < INACTIVE_SHARE:
        return {"is_active": False}
    if roll < INACTIVE_SHARE + CLOSED_SHARE:
        return schedule(today - dt.timedelta(days=rng.randint(*CLOSED_DAYS)))
    return {}


def create_courses(count: int, today: dt.date, rng: random.Random) -> list[Course]:
    categories = [
        Category.objects.get_or_create(
            name=name, defaults={"slug": slugify_title(name), "order": order}
        )[0]
        for order, name in enumerate(TOPICS)
    ]
    title_parts = []
    for category in categories:
        parts = list(itertools.product(TOPICS[category.name], TITLE_SUFFIXES))
        rng.shuffle(parts)
        title_parts.append(parts)
    courses = []
    for index in range(count):
        category_index, round_index = index % len(categories), index // len(categories)
        parts = title_parts[category_index]
        fields = regular_course(
            index, categories[category_index], parts[round_index % len(parts)], today, rng
        )
        courses.append(Course.objects.create(**(fields | regular_state(today, rng))))
    CurriculumItem.objects.bulk_create(
        CurriculumItem(
            course=course,
            order=order,
            title=CURRICULUM_STEPS[(order - 1) % len(CURRICULUM_STEPS)],
            description=rng.choice(CURRICULUM_DESCRIPTIONS),
        )
        for index, course in enumerate(courses)
        for order in range(1, CURRICULUM_SIZES[index % len(CURRICULUM_SIZES)] + 1)
    )
    return courses


def submitted_at(course: Course, now: dt.datetime, rng: random.Random) -> dt.datetime:
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    closed_days = max((now.date() - course.recruitment_deadline).days, 0)
    days_ago = closed_days + min(int(rng.expovariate(1 / MEAN_DAYS_AGO)), MAX_DAYS_AGO)
    seconds_in_day = (now - midnight).total_seconds() if days_ago == 0 else 24 * 60 * 60
    day_start = midnight - dt.timedelta(days=days_ago)
    return day_start + dt.timedelta(seconds=rng.uniform(0, seconds_in_day))


def build_application(
    index: int, course: Course, now: dt.datetime, rng: random.Random, fake: Faker
) -> Application:
    agreed_at = submitted_at(course, now, rng)
    wished_contact_date = agreed_at.date() + dt.timedelta(days=rng.randint(0, CONTACT_WITHIN_DAYS))
    contact_date = min(wished_contact_date, course.start_date)
    memo_lines = rng.choices(MEMO_LINE_COUNTS, weights=MEMO_LINE_WEIGHTS)[0]
    memo = "\n".join(rng.sample(MEMO_LINES, k=memo_lines))
    return Application(
        course=course,
        name=LONG_NAME if index == 0 else fake.name(),
        phone=fake.phone_number(),
        email=f"{fake.user_name()}.{index}@example.com",
        postal_code=fake.postal_code(),
        address=fake.road_address(),
        address_detail=fake.address_detail(),
        contact_date=contact_date,
        status=rng.choices(list(STATUS_WEIGHTS), weights=list(STATUS_WEIGHTS.values()))[0],
        admin_memo=memo,
        admin_memo_updated_at=min(agreed_at + dt.timedelta(hours=3), now) if memo else None,
        agreed_at=agreed_at,
        confirmation_sent_at=agreed_at,
        reminder_sent_at=dt.datetime.combine(contact_date, REMINDER_TIME, tzinfo=now.tzinfo),
    )


def create_applications(count: int, courses: list[Course], rng: random.Random, fake: Faker) -> None:
    demands = [
        APPLICATION_DEMANDS[index % len(APPLICATION_DEMANDS)] for index in range(len(courses))
    ]
    chosen = rng.choices(courses, weights=demands, k=count)
    now = timezone.localtime()
    Application.objects.bulk_create(
        (build_application(index, course, now, rng, fake) for index, course in enumerate(chosen)),
        batch_size=BATCH_SIZE,
    )
    Application.objects.update(
        created_at=F("agreed_at"), updated_at=Coalesce("admin_memo_updated_at", "agreed_at")
    )


class Command(BaseCommand):
    help = "빈 DB에 실행한 날을 기준으로 더미 교육과 신청을 만듭니다."

    @override
    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--courses", type=int, default=DEFAULT_COURSES)
        parser.add_argument("--applications", type=int, default=DEFAULT_APPLICATIONS)
        parser.add_argument("--seed", type=int, default=0)

    @override
    def handle(self, *args: object, **options: object) -> None:
        seed = cast("int", options["seed"])
        today = timezone.localdate()
        fake = Faker("ko_KR")
        fake.seed_instance(seed)
        rng = fake.random
        course_count = around(cast("int", options["courses"]), rng)
        application_count = around(cast("int", options["applications"]), rng)
        with transaction.atomic():
            if Course.objects.exists():
                message = "교육이 이미 있어 아무것도 넣지 않았습니다."
                raise CommandError(message)
            courses = create_courses(course_count, today, rng)
            create_applications(application_count, courses, rng, fake)
        self.stdout.write(f"교육 {course_count}개, 신청 {application_count}건을 만들었습니다.")
