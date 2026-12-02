# 0057. 로그, 트레이스, 오류 보고의 개인정보 기준: 저장 위치별로 예외 메시지를 다루고, 로그는 30일 보관

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 신청 저장이 DB 제약에 걸리면 PostgreSQL은 위반한 행 전체를 예외 메시지에 담습니다(`DETAIL: Failing row contains (...)`). 이 메시지가 여러 곳에 그대로 남았습니다(#137).
  - 앱 로그의 traceback, Celery 실패 로그의 본문, django-structlog `task_failed`의 `error` 필드
  - OpenTelemetry span의 예외 이벤트(`exception.message`, `exception.stacktrace`)와 span 상태 설명
  - PostgreSQL 서버 로그의 `DETAIL`과 실패한 SQL(`STATEMENT`). Django는 값을 SQL에 넣어 보내므로 `STATEMENT`에도 값이 있습니다. Alloy는 db 컨테이너 로그도 Loki로 보냅니다.
- 예외 메시지 기준은 Sentry에만 있었습니다. [ADR 0055](0055-sentry-error-reporting.md)는 모든 예외 메시지를 `[FILTERED]`로 바꿉니다.
- 같은 기준을 로그에 적용하면 운영에 필요한 정보도 사라집니다. SMTP 응답 코드([ADR 0039](0039-permanent-mail-rejection.md)), DB·Redis 연결 실패 이유, 어떤 제약에 걸렸는지가 그렇습니다(#141).
- 로그와 트레이스의 보관 기간을 정한 곳이 없었습니다. Loki는 지우지 않고, CloudWatch Logs는 기본값이 무기한입니다. [ADR 0028](0028-personal-data-retention.md)의 신청 삭제는 로그에 닿지 않습니다.
- OWASP Logging Cheat Sheet는 개인정보를 남기는 시점에 줄이고, 로그는 정한 기간보다 오래 두지 말고, 읽기 권한을 제한하라고 합니다. PostgreSQL 문서는 서버 로그에 행 데이터가 남는 것이 설계된 동작이니 접근을 제한하라고 합니다.

## 결정

**데이터 분류**

| 분류 | 예 | 로그와 트레이스 |
|---|---|---|
| 식별자 | `request_id`, `trace_id`, `application_id`, `user_id`, 교육 slug | 남깁니다. |
| 운영 값 | 상태, 페이지, 정렬, 날짜, 응답 코드, 걸린 시간, SQL 모양 | 남깁니다. |
| 접속 정보 | 클라이언트 IP, User-Agent | 남용 조사에 쓰므로 내부 로그에만 남기고, 보관 기간으로 묶습니다. |
| 신청자 값 | 이름, 전화번호, 이메일, 우편번호, 주소, 상세 주소, 검색어 | 남기지 않습니다. 검색어는 길이만 남깁니다. |

**저장 위치별 예외 메시지 기준**

| 저장 위치 | 예외 메시지 | 이유 |
|---|---|---|
| 외부로 나가는 것: Sentry, 트레이스 | 가립니다. 예외 종류와 스택만 보냅니다. | 우리 계정 밖에 저장됩니다. AWS에서 트레이스를 보낼 곳은 정하지 않았습니다([ADR 0056](0056-aws-deployment-architecture.md)). |
| 내부 로그: Loki, CloudWatch Logs | 남깁니다. 값이 들어가는 DB 오류만 바꿉니다. | 읽기 권한과 보관 기간으로 묶습니다. |
| PostgreSQL 서버 로그 | 오류의 첫 줄만 남깁니다. | 행 전체와 실패한 SQL이 남는 곳입니다. |

**내부 로그**

- JSON 로그 형식의 `format_exc_info`를 `hide_database_values_in_log`로 바꿉니다. Django, Celery worker, beat가 같은 `LOGGING`을 씁니다.
- DB 오류의 메시지는 PostgreSQL이 준 첫 줄과 `SQLSTATE`로 바꿉니다. 예: `new row for relation "applications_application" violates check constraint "..." (SQLSTATE 23514)`
  - `DETAIL`, `HINT`, `CONTEXT`는 남기지 않습니다.
  - 입력값 오류(`SQLSTATE` 22로 시작)는 첫 줄에 값이 들어가므로 첫 줄도 `[FILTERED]`로 바꿉니다.
  - 연결 실패처럼 PostgreSQL이 보낸 오류가 아니면 메시지를 그대로 둡니다.
- 같은 로그의 다른 필드에 들어간 같은 메시지도 바꿉니다. Celery 실패 로그의 본문과 `task_failed`의 `error`가 여기에 해당합니다.
- 예외가 담긴 로그에서는 이메일과 휴대전화 번호 모양의 문자열을 `[FILTERED]`로 바꿉니다. 다른 예외 메시지에 값이 섞였을 때의 안전망입니다.
- `exception`은 structlog의 `ExceptionDictTransformer`로 만든 구조화된 traceback입니다. 예외마다 `exc_type`, `exc_value`, `frames`가 있어, 연결된 예외와 예외 그룹에서도 메시지를 정확히 찾아 바꿉니다. 지역 변수는 넣지 않습니다.
- 요청 로그에 `search_length`를 남깁니다. 검색어를 가려도 어떤 길이의 검색이었는지 알 수 있습니다.

**Sentry와 트레이스**

- Sentry는 ADR 0055대로 예외 메시지를 모두 가립니다. DB 오류에는 태그 `sqlstate`와 `db_constraint`(제약 이름)를 붙입니다.
- 트레이스는 내보내기 직전에 예외 이벤트의 `exception.message`와 `exception.stacktrace`, span 상태 설명을 `[FILTERED]`로 바꿉니다. `exception.type`은 남깁니다.
  - OpenTelemetry 자동 설정의 trace 내보내기를 끄고(`OTEL_TRACES_EXPORTER=none`), OTLP 내보내기를 `SpanExporterWithoutExceptionMessages`로 감싸 직접 붙입니다.
  - psycopg는 `SQLSTATE`마다 예외 클래스가 달라, `exception.type`(`psycopg.errors.CheckViolation`)으로 원인을 알 수 있습니다. 상세는 같은 `trace_id`의 로그에서 봅니다.
- SQL span에는 지금처럼 값이 빠진 SQL 모양(`WHERE status = %s`)과 걸린 시간이 남습니다. 파라미터 값은 수집하지 않습니다.

**PostgreSQL 서버 로그**

- compose의 db를 `log_error_verbosity=terse`, `log_min_error_statement=panic`으로 띄웁니다. 오류의 첫 줄만 남습니다.
- 느린 쿼리 로그(`log_min_duration_statement`)는 켜지 않습니다. 켜면 검색어와 신청자 값이 들어간 SQL이 남습니다. 느린 쿼리는 트레이스의 SQL span으로 봅니다.

**보관 기간과 접근**

| 저장소 | 보관 기간 | 설정 |
|---|---|---|
| Loki | 30일 | compose의 `-store.retention=30d` |
| Tempo | 14일 | `observability/tempo.yaml`의 `block_retention` |
| CloudWatch Logs(web, worker, beat, nginx) | 30일 | 로그 그룹의 보관 기간. 읽기 권한은 운영자 역할에만 줍니다. |
| RDS 로그 | RDS 기본값 | 파라미터 그룹에 위 PostgreSQL 설정 두 개를 둡니다. CloudWatch Logs로 내보내지 않습니다. |
| ALB 접근 로그 | 켜지 않음 | 쿼리 문자열이 그대로 남습니다. 같은 요청은 Nginx 접근 로그가 검색어를 가린 채 남깁니다. |

**값이 필요할 때**

1. 로그의 `application_id`, `request_id`, `trace_id`로 요청과 작업을 찾고, 값은 DB에서 봅니다.
2. 느린 SQL은 트레이스의 SQL 모양과 요청 로그의 조건(상태, 페이지, 정렬, `search_length`)으로 `EXPLAIN ANALYZE`를 돌려 재현합니다.
3. PostgreSQL 오류의 `DETAIL`이 꼭 필요하면 DB 관리자가 두 설정을 기본값으로 되돌려 재현하고, 끝나면 다시 바꿉니다. 그동안 남은 로그는 보관 기간이 지나면 지워집니다.

## 검토한 대안

- **내부 로그도 모든 예외 메시지 가리기**: ADR 0055와 기준이 같아집니다. 하지만 `OperationalError` 하나로는 타임아웃, 연결 거부, 데드락을 구분할 수 없고, SMTP 응답 코드도 남지 않습니다.
- **우리가 정의한 예외의 메시지만 남기기(허용 목록)**: 모르는 메시지는 남지 않아 더 안전합니다. 하지만 라이브러리 오류(Redis, S3, Google API)의 이유를 볼 수 없고, 목록을 계속 관리해야 합니다.
- **DB 오류를 난 자리에서 메시지 없는 예외로 바꾸기(Django `execute_wrapper`)**: 로그, Sentry, span이 한 번에 깨끗해집니다. 하지만 psycopg 계측은 Django보다 아래에서 span을 만들어 원래 메시지를 남기고, 커밋할 때 나는 오류는 wrapper를 거치지 않습니다.
- **Collector의 `transform`·`redaction` processor**: OpenTelemetry 문서가 권하는 방식입니다. 하지만 core 배포판에 없어 contrib 이미지로 바꿔야 하고([ADR 0035](0035-redact-search-in-logs-and-traces.md)), 개인정보가 Collector까지 갑니다.
- **SpanProcessor에서 span 고치기**: `on_end`가 받는 span은 읽기 전용이고, 기록된 예외 이벤트를 바꾸는 공개 API가 없습니다.
- **Alloy에서 로그 줄 바꾸기**: 여러 줄 메시지가 어디서 끝나는지 정규식으로 알 수 없고, CloudWatch Logs로 가는 로그는 Alloy를 거치지 않습니다.
- **PostgreSQL이 ERROR를 남기지 않게 하기(`log_min_messages=log`)**: 첫 줄까지 남지 않습니다. 하지만 데드락 같은 서버 쪽 오류도 남지 않습니다.
- **느린 쿼리 로그를 켜고 값을 따로 보내기(Django `server_side_binding`)**: SQL 모양만 남길 수 있습니다. 하지만 같은 정보가 트레이스에 이미 있고, 쿼리를 보내는 방식을 모두 바꿔야 합니다.

## 결과

- 로그의 `exception`이 문자열 traceback에서 JSON 배열로 바뀝니다. Grafana에서는 `exc_type`, `exc_value`, `frames`로 읽습니다.
- DB 오류가 아닌 예외의 메시지는 내부 로그에 그대로 남습니다. 라이브러리가 메시지에 이름이나 주소를 넣으면 최대 30일 남습니다. 그런 예외를 찾으면 DB 오류처럼 바꾸는 대상에 더합니다.
- `exc_info` 없이 예외를 문자열로만 남기는 로그는 바꾸지 못합니다. Celery 재시도 로그(`retry: Retry in ...`)와 span의 `celery.retry.reason`이 그렇습니다. 지금 재시도하는 예외는 메시지를 우리가 정한 메일·Sheets 오류뿐입니다.
- 트레이스의 예외 이벤트에는 메시지와 스택이 없습니다.
- PostgreSQL 서버 로그에는 입력값 오류의 첫 줄(`invalid input syntax ...: "값"`)이 남을 수 있습니다. 신청 입력은 serializer에서 검증한 뒤 저장하므로 이런 오류가 나지 않습니다. 데드락의 `DETAIL`은 서버 로그에서도 볼 수 없습니다.
- AWS에는 Alloy가 없어, Nginx error 로그의 검색어([ADR 0048](0048-metric-labels-error-log-and-attempt-limits.md))는 CloudWatch Logs에 30일 남습니다.
- 접속 정보(IP)가 남는 기간이 30일로 정해집니다. 그보다 오래된 남용은 로그로 조사할 수 없습니다.
- 개인정보 필드가 새로 생기면 데이터 분류 표와 테스트의 개인정보 필드 목록을 함께 고칩니다.
