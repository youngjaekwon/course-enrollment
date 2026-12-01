from drf_spectacular.utils import OpenApiResponse

FORBIDDEN_FOR_NON_STAFF = OpenApiResponse(
    description="로그인하지 않았거나 staff가 아니거나, 변경 요청에 CSRF 토큰이 없습니다."
)
PAGE_OUT_OF_RANGE = OpenApiResponse(description="범위를 벗어난 페이지입니다.")
INVALID_FILTER = OpenApiResponse(description="필터 값이 잘못됐습니다. 키는 파라미터 이름입니다.")
