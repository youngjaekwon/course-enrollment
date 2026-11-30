# 0013. 앱 내부 레이어: 조회 조건은 모델에 두고 serializers를 나눔

- 상태: 승인, 레이어 목록은 [0015](0015-api-docs.md)에서 `schemas`를 더함
- 날짜: 2026-11-30

## 맥락

- [ADR 0003](0003-app-structure-and-data-model.md)은 템플릿 뷰와 API가 같이 쓰는 조회·변경 로직을 `services`에 두기로 했습니다.
- 교육 API(#2)에서 같이 쓸 로직은 "공개된 교육만", "커리큘럼을 함께 가져옴"이었습니다. 둘 다 모델에 대한 조건이라 `services` 함수는 쿼리 하나를 감싸는 데 그쳤습니다.
- `services`에서 교육을 찾고 404까지 처리하면, DRF generic view가 이미 하는 조회·404·객체 권한 검사를 `get_object`를 덮어써서 다시 구현해야 했습니다.
- serializer와 API 뷰를 한 파일(`api.py`)에 두면 응답 형태·입력 검증과 요청 처리가 한 파일에 섞입니다.

## 결정

**조회 조건은 모델에 둡니다**

- 공개 여부, 함께 가져올 관계 같은 조회 조건은 모델의 QuerySet 메서드로 만듭니다. 예: `Course.objects.active().with_curriculum()`
- 기본 정렬은 모델의 `Meta.ordering`에 둡니다.
- 템플릿 뷰와 API는 이 QuerySet을 같이 씁니다.

**`services`는 모델 하나로 끝나지 않을 때만 만듭니다**

- 여러 모델을 함께 바꾸는 작업, 트랜잭션, 캐시, 외부 효과(메일 작업 등)가 얽힌 로직이 대상입니다.
- 쿼리 하나를 감싸기만 하는 함수는 만들지 않습니다.

**serializers를 레이어로 둡니다**

- serializer는 앱의 `serializers.py`에, API 뷰는 `api.py`에 둡니다.
- 레이어는 `api` · `admin` · `tasks` · `receivers` · `views` · `urls` → `serializers` → `services` → `models`이고 import-linter로 강제합니다.
- serializer는 `services`를 부를 수 있지만, `services`와 `models`는 serializer를 import할 수 없습니다.

## 검토한 대안

- **ADR 0003대로 공유 로직을 모두 `services`에 둠**: 규칙이 하나라 단순하지만, 지금은 쿼리 하나를 감싸는 함수와 DRF 기본 동작을 다시 구현하는 코드만 늘어납니다.
- **serializer를 `api.py`에 같이 둠**: 파일은 적지만, 신청 API(#5)처럼 입력 검증이 커지면 검증 규칙과 요청 처리가 한 파일에 섞입니다.
- **serializers를 레이어 계약 밖에 둠**: `pyproject.toml`을 고치지 않아도 되지만, `models`가 serializer를 import해도 검사에서 잡히지 않습니다.

## 결과

- ADR 0003의 "앱 내부 레이어" 부분을 대체합니다. 디렉터리, 앱 의존 방향, 데이터 모델은 그대로입니다.
- 교육 캐싱(#4)은 캐시가 얽히므로 그때 `courses/services.py`를 만들고, 템플릿 뷰와 API가 그 함수를 부르도록 바꿉니다.
- 로직이 모델 하나로 끝나는지는 판단이 필요합니다. 애매하면 모델에 먼저 두고, 위 조건이 생기면 `services`로 옮깁니다.
