# 0014. 관측 데이터의 개인정보

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 관리자 신청 API, 내보내기 API, Django admin 검색은 이름, 이메일, 전화번호를 URL의 검색어(`search`, `q`)로 받습니다. URL은 Nginx 접근 로그(요청 줄, Referer), 앱 로그, runserver 접근 로그, span의 URL 속성, 요청 시간 메트릭의 `http.target` 라벨, Nginx error 로그에 남습니다.
- OpenTelemetry Django 계측은 view를 찾았고 route가 비어 있지 않을 때만 메트릭의 `http.target`을 route로 바꿉니다. 그래서 404, 끝 슬래시 리다이렉트, 교육 목록(`/`)은 쿼리가 붙은 원래 주소가 Prometheus 라벨로 남고, 스캐너가 보내는 임의 경로마다 시계열이 늘어납니다.
- 신청 저장이 DB 제약에 걸리면 PostgreSQL은 위반한 행 전체를 예외 메시지(`DETAIL: Failing row contains (...)`)에 담습니다. 이 메시지가 앱 로그의 traceback, Celery 실패 로그, span의 예외 이벤트, PostgreSQL 서버 로그에 남습니다. Django는 값을 SQL에 넣어 보내므로 서버 로그의 실패한 SQL에도 값이 있습니다.
- sentry-sdk 3.x의 기본 설정은 요청 본문, 사용자 정보, 오류 지점의 로컬 변수, SQL 파라미터 값을 보냅니다. 이를 막아도 `X-Forwarded-For` 헤더와 Redis 브레드크럼(신청 제한 키)에 클라이언트 IP가 남습니다. Sentry 서버의 기본 Data Scrubber는 비밀번호나 토큰 같은 키의 값만 마스킹합니다.
- 예외 메시지를 모두 지우면 운영에 필요한 정보도 사라집니다. SMTP 응답 코드, DB·Redis 연결 실패 이유, 어떤 제약에 걸렸는지가 그렇습니다.
- 로그와 트레이스는 신청을 삭제해도 남습니다([신청 개인정보 보관](0025-applicant-data-retention.md)). Loki는 기본적으로 로그를 지우지 않고, CloudWatch Logs의 기본 보관 기간은 무기한입니다.
- OWASP Logging Cheat Sheet는 개인정보를 기록하는 시점에 줄이고, 정한 기간보다 오래 보관하지 말고, 읽기 권한을 제한하라고 권합니다. PostgreSQL 문서는 서버 로그에 행 데이터가 남는 것이 의도된 동작이므로 접근을 제한하라고 안내합니다.

## 결정

### 데이터 분류

| 분류 | 예 | 로그와 트레이스 |
|---|---|---|
| 식별자 | `request_id`, `trace_id`, `application_id`, `user_id`, 교육 슬러그 | 남깁니다. |
| 운영 값 | 상태, 페이지, 정렬, 날짜, 응답 코드, 걸린 시간, SQL 모양 | 남깁니다. |
| 접속 정보 | 클라이언트 IP, User-Agent | 남용 조사에 필요하므로 내부 로그에만 남기고, 보관 기간을 제한합니다. |
| 신청자 값 | 이름, 전화번호, 이메일, 우편번호, 주소, 상세 주소, 검색어 | 남기지 않습니다. 검색어는 길이만 남깁니다. |

### 저장 위치별 예외 메시지

| 저장 위치 | 예외 메시지 | 이유 |
|---|---|---|
| 외부로 나가는 곳: Sentry, 트레이스 | 마스킹합니다. 예외 종류와 스택만 보냅니다. | 우리 계정 밖에 저장됩니다. AWS에서 트레이스를 보낼 곳도 정하지 않았습니다([AWS 배포 구조](0012-aws-deployment.md)). |
| 내부 로그: Loki, CloudWatch Logs | 남깁니다. 값이 들어가는 DB 오류만 바꿉니다. | 읽기 권한과 보관 기간으로 보호합니다. |
| PostgreSQL 서버 로그 | 오류의 첫 줄만 남깁니다. | 행 전체와 실패한 SQL이 남는 곳입니다. |

### 검색어 마스킹

- `search`와 `q`의 값만 `[FILTERED]`로 바꾸고, 경로와 다른 파라미터는 남깁니다. 어떤 조건과 페이지로 조회했는지 알아야 문제를 추적할 수 있기 때문입니다.
- Django admin의 교육 검색어도 함께 마스킹됩니다. 경로마다 마스킹할 파라미터를 나누면 설정이 복잡해지므로 나누지 않습니다.
- 마스킹하는 곳은 다음과 같습니다.
  - Nginx 접근 로그: `map`으로 요청 줄과 Referer의 값을 바꾼 로그 형식을 사용합니다.
  - 앱 로그: structlog 공통 처리기가 URL이 든 필드의 값을 바꿉니다. runserver 접근 로그도 이 처리기를 거칩니다. 요청 로그에는 검색어 길이(`search_length`)를 남깁니다.
  - 트레이스: Django 계측에 넘긴 `request_hook`이 span의 URL 속성을 바꿉니다. Django 계측은 span을 시작한 뒤 URL 속성을 다시 쓰므로, 그 뒤에 실행되는 `request_hook`에서만 값을 바꿀 수 있습니다.
  - Loki: Alloy가 모든 컨테이너 로그 줄을 Loki로 보내기 전에 값을 바꿉니다. 형식을 정할 수 없는 Nginx error 로그도 여기서 마스킹합니다. 앱이나 Nginx에서 빠뜨린 곳이 생겨도 Loki에는 남지 않습니다.
  - Sentry: 쿼리 파라미터는 보내고 `search`, `q`의 값만 마스킹합니다.

### 메트릭 라벨

- 요청 시간 메트릭의 `http.target`을 URL route로 바꿉니다. route가 빈 문자열이면 `/`로 둡니다.
- URL을 찾지 못한 요청은 메트릭에서 `http.target`을 뺍니다. route를 알 수 없을 때 `http.route`를 두지 않는 OpenTelemetry 의미 규약과 같은 방식입니다.

### 내부 로그의 예외

- 로그의 traceback은 structlog의 구조화된 형식(`exc_type`, `exc_value`, `frames`)으로 남깁니다. 연결된 예외와 예외 그룹에서도 메시지를 정확히 찾아 바꿀 수 있습니다. 지역 변수는 넣지 않습니다. Django, Celery worker, beat가 같은 로그 설정을 사용합니다.
- PostgreSQL이 보낸 DB 오류의 메시지는 첫 줄과 `SQLSTATE`로 바꿉니다. `DETAIL`, `HINT`, `CONTEXT`는 남기지 않습니다. 예: `new row for relation "applications_application" violates check constraint "..." (SQLSTATE 23514)`
- 입력값 오류(`SQLSTATE`가 22로 시작)는 첫 줄에도 값이 들어가므로 첫 줄도 `[FILTERED]`로 바꿉니다.
- 연결 실패처럼 PostgreSQL이 보내지 않은 오류는 메시지를 그대로 둡니다.
- 같은 로그의 다른 필드에 들어간 같은 메시지도 바꿉니다. Celery 실패 로그의 본문과 `task_failed`의 `error`가 해당합니다.
- 예외가 담긴 로그에서는 이메일과 휴대전화 번호 형태의 문자열을 `[FILTERED]`로 바꿉니다. 다른 예외 메시지에 값이 섞였을 때를 대비합니다.
- 메일 발송 오류는 발송 단계에서 수신자 주소를 뺀 예외로 바꿉니다([메일 발송과 복구](0027-mail-delivery.md)).

### 트레이스의 예외

- span을 내보내기 직전에 예외 이벤트의 `exception.message`, `exception.stacktrace`와 span 상태 설명을 `[FILTERED]`로 바꿉니다. `exception.type`은 남깁니다. OpenTelemetry 자동 설정의 trace 내보내기를 끄고, 메시지를 지우는 exporter로 감싼 OTLP 내보내기를 직접 연결합니다.
- psycopg는 `SQLSTATE`마다 예외 클래스가 달라서 `exception.type`(예: `psycopg.errors.CheckViolation`)만으로 원인을 알 수 있습니다. 자세한 내용은 같은 `trace_id`의 로그에서 확인합니다.
- SQL span에는 값이 빠진 SQL 모양(`WHERE status = %s`)과 걸린 시간만 남습니다. 파라미터 값은 수집하지 않습니다.

### Sentry

- 요청 본문, 사용자 정보, 오류 지점의 로컬 변수, SQL 파라미터 값을 보내지 않습니다(`data_collection`).
- 이름에 `forwarded`, `-ip`, `remote-`, `via`, `-user`가 들어간 요청 헤더는 값을 마스킹합니다. 클라이언트 주소를 담는 헤더로, 예전 기본값(`send_default_pii=False`)과 같은 동작을 원할 때 Sentry가 안내하는 목록입니다.
- Redis 통합을 끕니다. 캐시와 브로커 명령의 브레드크럼이 남지 않습니다.
- 예외 메시지는 모두 `[FILTERED]`로 바꾸고, 예외 종류와 스택은 보냅니다. DB 오류에는 `sqlstate`와 `db_constraint`(제약 이름) 태그를 붙입니다.

### PostgreSQL 서버 로그

- `log_error_verbosity=terse`, `log_min_error_statement=panic`으로 실행합니다. 오류의 첫 줄만 남고 `DETAIL`과 실패한 SQL은 남지 않습니다.
- 느린 쿼리 로그(`log_min_duration_statement`)는 켜지 않습니다. 켜면 검색어와 신청자 값이 들어간 SQL이 남습니다. 느린 쿼리는 트레이스의 SQL span으로 확인합니다.

### 보관 기간과 접근

| 저장소 | 보관 기간 | 설정 |
|---|---|---|
| Loki | 30일 | compose의 `-store.retention=30d` |
| Tempo | 14일 | `observability/tempo.yaml`의 `block_retention` |
| CloudWatch Logs(web, worker, beat, nginx) | 30일 | 로그 그룹의 보관 기간. 읽기 권한은 운영자 역할에만 부여합니다. |
| RDS 로그 | RDS 기본값 | 파라미터 그룹에 위 PostgreSQL 설정 두 개를 둡니다. CloudWatch Logs로 내보내지 않습니다. |
| ALB 접근 로그 | 켜지 않음 | 쿼리 문자열이 그대로 남기 때문입니다. 같은 요청은 Nginx 접근 로그에 검색어를 마스킹한 채 남습니다. |

### 값이 필요할 때

1. 로그의 `application_id`, `request_id`, `trace_id`로 요청과 작업을 찾고, 값은 DB에서 확인합니다.
2. 느린 SQL은 트레이스의 SQL 모양과 요청 로그의 조건(상태, 페이지, 정렬, `search_length`)으로 `EXPLAIN ANALYZE`를 실행해 재현합니다.
3. PostgreSQL 오류의 `DETAIL`이 꼭 필요하면 DB 관리자가 두 설정을 기본값으로 되돌려 재현하고, 끝나면 다시 바꿉니다. 그동안 남은 로그는 보관 기간이 지나면 삭제됩니다.

### 개인정보를 담는 쿼리 파라미터를 추가할 때

다음 네 곳의 목록을 함께 고칩니다.

- `nginx/default.conf`: 요청 줄과 Referer를 바꾸는 `map` 두 개
- `src/config/telemetry.py`: 앱 로그와 트레이스에 쓰는 `SEARCH_VALUE` 정규식
- `src/config/telemetry.py`: Sentry에 쓰는 `SEARCH_PARAMETERS`
- `observability/config.alloy`: `stage.replace`의 정규식

## 검토한 대안

- **쿼리 문자열을 아예 남기지 않기**: 가장 단순합니다. 하지만 어떤 조건과 페이지로 조회했는지 알 수 없어 문제를 추적하기 어렵습니다.
- **검색어를 POST 본문으로 받기**: URL에 남지 않습니다. 하지만 주소 쿼리로 화면 상태를 공유하는 방식([docs/frontend.md](../frontend.md))과 맞지 않습니다.
- **OpenTelemetry Collector의 `transform`·`redaction` processor**: OpenTelemetry 문서가 권하는 방식이고 앱 코드를 바꾸지 않습니다. 하지만 core 배포판에 없어 contrib 이미지로 바꿔야 하고, 개인정보가 Collector까지 전달됩니다. 앱 로그와 Nginx 로그는 따로 처리해야 합니다.
- **메트릭 View로 `http.target` 라벨을 모두 빼기**: SDK 설정만 바꾸면 됩니다. 하지만 대시보드에서 route별 요청 수와 응답 시간을 볼 수 없습니다.
- **새 HTTP 의미 규약(`OTEL_SEMCONV_STABILITY_OPT_IN=http`)**: 메트릭이 `http.route`만 사용합니다. 하지만 `url.query`가 `?` 없이 시작해서, 검색어 정규식이 첫 파라미터를 찾지 못합니다.
- **Nginx error 로그 수준을 `crit`로 올리기**: 검색어는 남지 않습니다. 하지만 502·504의 원인도 볼 수 없습니다.
- **내부 로그에서도 모든 예외 메시지 마스킹**: Sentry와 기준이 같아집니다. 하지만 `OperationalError` 하나로는 타임아웃, 연결 거부, 데드락을 구분할 수 없고 SMTP 응답 코드도 남지 않습니다.
- **우리가 정의한 예외의 메시지만 남기기(허용 목록)**: 모르는 메시지는 남지 않아 더 안전합니다. 하지만 Redis, S3, Google API 같은 라이브러리 오류의 원인을 볼 수 없고, 목록을 계속 관리해야 합니다.
- **DB 오류가 발생한 곳에서 메시지 없는 예외로 바꾸기(Django `execute_wrapper`)**: 로그, Sentry, span을 한 번에 처리합니다. 하지만 psycopg 계측은 Django보다 아래에서 span을 만들어 원래 메시지를 남기고, 커밋할 때 발생하는 오류는 wrapper를 거치지 않습니다.
- **SpanProcessor에서 span 수정**: `on_end`가 받는 span은 읽기 전용이고, 기록된 예외 이벤트를 바꾸는 공개 API가 없습니다.
- **Alloy에서 예외 메시지 바꾸기**: 여러 줄 메시지가 어디서 끝나는지 정규식으로 알 수 없고, CloudWatch Logs로 가는 로그는 Alloy를 거치지 않습니다.
- **PostgreSQL이 ERROR를 기록하지 않게 하기(`log_min_messages=log`)**: 첫 줄도 남지 않습니다. 하지만 데드락 같은 서버 쪽 오류도 남지 않습니다.
- **느린 쿼리 로그를 켜고 값을 따로 보내기(Django `server_side_binding`)**: SQL 모양만 남길 수 있습니다. 하지만 같은 정보가 트레이스에 이미 있고, 쿼리를 보내는 방식을 모두 바꿔야 합니다.
- **Sentry 예외 메시지에서 PostgreSQL `DETAIL`만 지우기**: 제약 이름이 담긴 첫 줄은 남길 수 있습니다. 하지만 `invalid input syntax for type ...: "값"`처럼 첫 줄에 값이 들어가는 오류가 있고, 라이브러리마다 메시지에 무엇을 넣는지 미리 알 수 없습니다.
- **Sentry 서버의 Advanced Data Scrubbing**: 정규식으로 이메일과 전화번호는 마스킹할 수 있습니다. 하지만 형식이 정해지지 않은 이름과 주소는 마스킹하지 못하고, 개인정보가 서버에 도착한 뒤에 지우는 방식입니다.
- **Redis 브레드크럼에서 키만 지우기**: 캐시 적중 같은 흐름은 남길 수 있습니다. 하지만 키를 지우는 처리를 따로 둬야 하고, 오류를 분석할 때 Redis 명령 기록이 필요했던 적이 없습니다.

## 결과

- 로그의 `exception`은 JSON 배열입니다. Grafana에서는 `exc_type`, `exc_value`, `frames`로 읽습니다.
- Sentry 이슈 제목에는 `IntegrityError: [FILTERED]`처럼 예외 종류만 보입니다. 발생 위치는 스택의 코드 위치로 찾습니다.
- DB 오류가 아닌 예외의 메시지는 내부 로그에 그대로 남습니다. 라이브러리가 메시지에 이름이나 주소를 넣으면 최대 30일 남습니다. 그런 예외를 발견하면 DB 오류처럼 바꾸는 대상에 추가합니다.
- `exc_info` 없이 예외를 문자열로만 남기는 로그는 바꾸지 못합니다. Celery 재시도 로그(`retry: Retry in ...`)와 span의 `celery.retry.reason`이 해당합니다. 지금 재시도하는 예외는 메시지를 직접 정한 메일·Sheets 오류뿐입니다.
- PostgreSQL 서버 로그에는 입력값 오류의 첫 줄(`invalid input syntax ...: "값"`)이 남을 수 있습니다. 신청 입력은 serializer에서 검증한 뒤 저장하므로 이 오류는 발생하지 않습니다. 데드락의 `DETAIL`은 서버 로그에서도 볼 수 없습니다.
- Nginx는 같은 이름의 파라미터가 여러 번 오면 마지막 값만 마스킹합니다. 화면은 `search`를 한 번만 보냅니다.
- Sentry는 파라미터 이름의 일부만 맞아도 값을 마스킹합니다. 이름에 `q`가 들어간 다른 파라미터가 생기면 그 값도 마스킹됩니다. 지금은 해당하는 파라미터가 없습니다.
- 메트릭 라벨 처리는 Django 계측 내부의 `request.META` 키에 의존합니다. 계측 버전을 올린 뒤 메트릭 라벨 테스트가 실패하면 이 부분을 다시 확인합니다. URL을 찾지 못한 요청은 대시보드에서 `http_target` 없이 한 줄로 묶입니다.
- Alloy를 거치지 않는 곳(Docker 로그 파일, `docker compose logs`)에는 Nginx error 로그의 원래 주소가 남습니다. AWS에는 Alloy가 없어 Nginx error 로그의 검색어가 CloudWatch Logs에 30일 동안 남습니다.
- 접속 정보(IP)는 30일 동안만 남으므로, 그보다 오래된 남용은 로그로 조사할 수 없습니다.
- 개인정보 필드가 새로 생기면 위 데이터 분류 표와 테스트의 개인정보 필드 목록을 함께 고칩니다.
