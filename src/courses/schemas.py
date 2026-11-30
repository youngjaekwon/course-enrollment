from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from common.schemas import PAGE_OUT_OF_RANGE
from courses.serializers import CourseDetailSerializer, CourseSummarySerializer

course_list_schema = extend_schema(
    summary="공개 교육 목록",
    description="공개된 교육을 등록 순서대로 한 페이지에 20개씩 반환합니다. 커리큘럼은 빠집니다.",
    responses={
        200: CourseSummarySerializer,
        404: PAGE_OUT_OF_RANGE,
    },
)

course_detail_schema = extend_schema(
    summary="교육 상세",
    description="공개된 교육 하나와 커리큘럼을 순서대로 반환합니다.",
    parameters=[
        OpenApiParameter(
            "slug",
            str,
            OpenApiParameter.PATH,
            description="교육 제목에서 만든 slug입니다. 한글을 포함할 수 있습니다.",
        ),
    ],
    responses={
        200: CourseDetailSerializer,
        404: OpenApiResponse(description="비공개이거나 없는 교육입니다."),
    },
)
