from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from common.schemas import INVALID_FILTER, PAGE_OUT_OF_RANGE
from courses.models import RELATED_COURSE_LIMIT
from courses.serializers import (
    CourseDetailSerializer,
    CourseFacetsSerializer,
    CourseFilterSerializer,
    CourseListFilterSerializer,
    CourseSummarySerializer,
)

COURSE_SLUG = OpenApiParameter(
    "slug",
    str,
    OpenApiParameter.PATH,
    description="교육 제목에서 만든 slug입니다. 한글을 포함할 수 있습니다.",
)
COURSE_NOT_FOUND = OpenApiResponse(description="비공개이거나 없는 교육입니다.")

course_list_schema = extend_schema(
    summary="공개 교육 목록",
    description=(
        "공개된 교육을 찾고 걸러 정렬해 한 페이지에 20개씩 반환합니다. "
        "`page_size`로 40개를 고릅니다. 커리큘럼은 빠지고 개수만 들어 있습니다. "
        "쿼리 파라미터가 없는 첫 페이지는 캐시에서 반환합니다."
    ),
    parameters=[CourseListFilterSerializer],
    responses={
        200: CourseSummarySerializer,
        400: INVALID_FILTER,
        404: PAGE_OUT_OF_RANGE,
    },
)

course_facets_schema = extend_schema(
    summary="교육 조건별 건수",
    description=(
        "목록과 같은 조건을 받아 선택지마다 교육 수를 반환합니다. "
        "분야, 난이도, 진행 방식, 마감 임박은 각각 자기 조건만 빼고 셉니다. "
        "같은 묶음에서 선택지를 더 고르면 결과가 몇 건 늘어나는지 보여 주기 위해서입니다."
    ),
    parameters=[CourseFilterSerializer],
    responses={200: CourseFacetsSerializer, 400: INVALID_FILTER},
)

course_detail_schema = extend_schema(
    summary="교육 상세",
    description=(
        "공개된 교육 하나와 커리큘럼을 순서대로 반환합니다. 모집이 마감된 교육도 반환합니다."
    ),
    parameters=[COURSE_SLUG],
    responses={200: CourseDetailSerializer, 404: COURSE_NOT_FOUND},
)

related_course_list_schema = extend_schema(
    summary="같은 분야 교육",
    description=(
        "같은 분야의 공개되고 모집 중인 다른 교육을 마감이 가까운 순서로 "
        f"최대 {RELATED_COURSE_LIMIT}개 반환합니다. 페이지를 나누지 않습니다. "
        "같은 분야 교육이 없거나 분야가 정해지지 않은 교육이면 빈 목록입니다."
    ),
    parameters=[COURSE_SLUG],
    responses={200: CourseSummarySerializer(many=True), 404: COURSE_NOT_FOUND},
)
