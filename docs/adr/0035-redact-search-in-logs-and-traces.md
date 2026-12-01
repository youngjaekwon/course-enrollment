# 0035. 접근 로그와 트레이스의 검색어 가리기: 남기는 곳마다 `search` 값만 가림

- 상태: 승인, `search`만 가리는 범위는 대체됨 ([0037](0037-list-filter-input.md)), 가리는 곳은 메트릭 라벨과 Loki로 넓어짐 ([0048](0048-metric-labels-error-log-and-attempt-limits.md))
- 날짜: 2026-12-01

## 맥락

- 관리자 신청 API와 내보내기 API는 이름, 이메일, 전화번호를 `?search=`로 받습니다. 요청 URL이 그대로 남는 곳에 신청자의 개인정보가 함께 남았습니다(#77).
- URL은 nginx 접근 로그(요청 줄, Referer), `django_structlog`의 `request` 키, 개발 서버(runserver)의 접근 로그, OpenTelemetry span의 URL 속성(`http.url`, `http.target`, `url.query`)에 남습니다. Gunicorn은 접근 로그를 쓰지 않습니다.
- 로그와 트레이스는 [ADR 0025](0025-observability-pipeline.md)대로 Loki와 Tempo에 모이고, [ADR 0028](0028-personal-data-retention.md)의 신청 삭제와 상관없이 남습니다.
- OpenTelemetry Django 계측은 span을 연 뒤 URL 속성을 다시 써서, span processor로는 값을 바꿀 수 없습니다. 계측을 켤 때 넘기는 `request_hook`만 그 뒤에 실행됩니다.

## 결정

- 남기는 곳마다 `search` 파라미터의 값만 `[FILTERED]`로 바꿉니다. 경로와 다른 파라미터는 그대로 둡니다.
  - nginx: `map`으로 요청 줄과 Referer의 값을 바꾼 `redacted` 로그 형식을 씁니다.
  - 앱 로그: structlog 공통 처리기에 `redact_logged_urls`를 넣어 `request`와 `event` 값을 바꿉니다. runserver 접근 로그도 이 처리기를 거칩니다.
  - 트레이스: Django만 자동 계측에서 빼고(`OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=django`), `request_hook`을 넘겨 직접 계측합니다. hook이 span의 URL 속성에서 값을 바꿉니다.

## 검토한 대안

- **쿼리 문자열을 아예 남기지 않기**: 가장 단순하지만, 어떤 조건과 페이지로 조회했는지 알 수 없어 문제를 추적하기 어렵습니다.
- **OpenTelemetry Collector에서 속성 바꾸기**: 앱 코드는 그대로지만, 쓰고 있는 core 배포판에는 속성을 바꾸는 processor가 없어 contrib 이미지로 바꿔야 합니다. 앱 로그와 nginx 로그는 따로 처리해야 합니다.
- **검색을 POST 본문으로 받기**: URL에 남지 않지만, 조회를 POST로 바꾸면 주소 쿼리로 화면 상태를 공유하는 방식([docs/frontend.md](../frontend.md))과 맞지 않습니다.

## 결과

- 개인정보를 담는 쿼리 파라미터가 새로 생기면 nginx `map`과 `SEARCH_VALUE` 정규식을 함께 고칩니다.
- nginx는 같은 이름의 파라미터가 여러 번 오면 마지막 값만 가립니다. 화면은 `search`를 한 번만 보냅니다.
- Django 계측을 직접 켜므로, OpenTelemetry 자동 계측 설정으로 Django 계측 옵션을 바꿀 수 없습니다.
