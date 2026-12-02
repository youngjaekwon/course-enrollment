# 0055. Sentry 선택 연동: settings에서 켜고, 개인정보는 SDK가 보내기 전에 막음

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- [ADR 0007](0007-observability.md)과 [ADR 0025](0025-observability-pipeline.md)는 `SENTRY_DSN`이 있을 때만 Sentry를 켜기로 했습니다(#17). Sentry 서버는 compose에 두지 않고 sentry.io로 보냅니다.
- sentry-sdk 3.x는 `send_default_pii`를 없애고 `data_collection`으로 바꿨습니다. 기본값은 요청 본문, 사용자 정보, 오류 지점의 로컬 변수, SQL 브레드크럼의 파라미터 값을 모두 보냅니다.
- 기본 설정으로 신청 저장이 DB 제약에 걸리게 해 보니, 이벤트 하나에 신청자의 이름, 전화번호, 이메일, 우편번호, 주소, 상세 주소가 여러 곳에 실렸습니다.
  - 요청 본문(`request.data`)
  - 오류 지점의 로컬 변수(`validated_data` 등)
  - SQL 브레드크럼의 파라미터 값(`db.params`)
  - 예외 메시지. PostgreSQL은 제약을 위반한 행 전체를 `DETAIL: Failing row contains (...)`에 담습니다.
- 관리자 검색 요청에서 오류가 나면 검색어가 `query_string`에 그대로 실립니다. [ADR 0035](0035-redact-search-in-logs-and-traces.md)가 로그와 트레이스에서 가린 값입니다.
- 위 경로를 막은 뒤 sentry.io로 보낸 이벤트에는 신청자 IP가 남았습니다. 요청 헤더 `X-Forwarded-For`와, IP가 들어간 신청 시도 제한 키([ADR 0048](0048-metric-labels-error-log-and-attempt-limits.md))를 기록한 Redis 브레드크럼입니다.
- Sentry 서버의 기본 Data Scrubber는 비밀번호나 토큰 같은 키의 값만 가리고, 이름과 주소는 가리지 않습니다.

## 결정

**켜는 곳**

- `local`과 `production` settings의 끝에서 `start_error_reporting`을 부릅니다. DSN이 비어 있으면 아무것도 하지 않습니다.
  - Sentry의 Django 가이드대로 settings에서 켜므로, web, Celery worker, beat가 같은 설정으로 켜집니다. worker는 자식 프로세스를 만들기 전에 settings를 읽으므로 Celery 작업의 오류도 잡힙니다.
  - `environment`에는 settings 이름(`local`, `production`)을 넣어 개발 스택과 운영의 이벤트를 나눕니다.
- `test` settings에서는 켜지 않습니다. 테스트는 `.env`에 DSN이 있어도 Sentry로 보내지 않습니다. Sentry 동작을 보는 테스트만 가짜 DSN으로 켜고, 보내기 직전(`transport.capture_envelope`)에 이벤트를 가로챕니다.
- compose는 `SENTRY_DSN`을 비밀값 규칙(`${VAR:?}`)의 예외로 두고 `${SENTRY_DSN:-}`로 받습니다. [ADR 0020](0020-google-sheets-export.md)과 같은 이유로, 빈 값은 기능을 끈다는 뜻입니다.
- 트레이스는 OpenTelemetry가 맡으므로(ADR 0025) Sentry의 트레이싱(`traces_sample_rate`)은 켜지 않고 오류만 보냅니다.

**보내지 않는 것**

- `data_collection`으로 요청 본문(`http_bodies`), 사용자 정보(`user_info`), 로컬 변수(`stack_frame_variables`), SQL 파라미터 값(`database_query_data`)을 끕니다.
- 쿼리 파라미터는 남기고, `search`와 `q`의 값만 가립니다(`url_query_params`). ADR 0035와 같은 범위입니다.
- 요청 헤더 중 클라이언트 주소를 담는 헤더(`forwarded`, `-ip`, `remote-`, `via`, `-user`가 이름에 들어간 것)의 값을 가립니다(`http_headers`). Sentry가 예전 기본값(`send_default_pii=False`)과 같게 하려면 쓰라고 안내하는 목록입니다.
- Redis 통합을 끕니다. 캐시와 브로커 명령의 브레드크럼이 남지 않습니다.
- 예외 메시지는 `before_send`에서 모두 `[FILTERED]`로 바꿉니다. 예외 종류와 스택은 그대로 보냅니다.

## 검토한 대안

- **예외 메시지에서 PostgreSQL `DETAIL`만 지우기**: 위반한 제약 이름이 담긴 첫 줄을 남길 수 있습니다. 하지만 `invalid input syntax for type ...: "값"`처럼 첫 줄에 값이 들어가는 오류도 있고, 라이브러리마다 메시지에 무엇을 넣는지 미리 알 수 없습니다.
- **Sentry 서버의 Advanced Data Scrubbing**: 정규식으로 이메일과 전화번호는 가릴 수 있지만, 정해진 형식이 없는 이름과 주소는 가리지 못합니다. 개인정보가 서버까지 간 뒤에 지우는 방식이기도 합니다.
- **Redis 브레드크럼에서 키만 지우기(`before_breadcrumb`)**: 캐시 적중 여부 같은 흐름은 남지만, 키를 지우는 처리를 따로 둬야 합니다. 오류를 볼 때 Redis 명령 기록이 필요했던 적은 없습니다.
- **`production`에서만 켜기**: cookiecutter-django처럼 개발 중 오류가 섞이지 않습니다. 하지만 `.env`에 DSN을 넣어도 개발 스택에서는 켜지지 않아, 연동을 확인하려면 운영 형태로 띄워야 합니다. 개발 스택의 이벤트는 `environment`로 나눠 봅니다.
- **`wsgi.py`와 Celery 시그널에서 켜기(OpenTelemetry와 같은 자리)**: test settings와 상관없이 테스트에서 꺼집니다. 하지만 Celery 작업 실행을 감싸려면 worker가 자식 프로세스를 만들기 전(`celeryd_init`)에 켜야 해서, OpenTelemetry를 켜는 `worker_process_init`과 다른 시그널을 하나 더 둬야 합니다. Sentry 가이드는 settings에서 켜기를 권합니다.

## 결과

- Sentry 이슈 제목에는 `IntegrityError: [FILTERED]`처럼 예외 종류만 보입니다. 어디서 났는지는 스택의 코드 위치로 찾습니다.
- Redis 명령(캐시, Celery 브로커)은 이벤트의 브레드크럼에 남지 않습니다.
- 테스트 settings는 Redis 대신 메모리 캐시를 써서, Redis 브레드크럼은 테스트로 확인하지 못합니다. 개발 스택에서 직접 확인했습니다.
- 관리 명령(`migrate`, `check` 등)도 settings를 읽으므로, DSN이 있으면 Sentry가 켜집니다. 오류가 나지 않으면 보내는 것은 없습니다.
- 개인정보를 담는 쿼리 파라미터가 새로 생기면 ADR 0035와 [ADR 0048](0048-metric-labels-error-log-and-attempt-limits.md)의 Nginx `map`, `SEARCH_VALUE`, Alloy 정규식과 함께 `SEARCH_PARAMETERS`도 고칩니다.
- `url_query_params`는 키 이름의 일부만 맞아도 값을 가립니다. 이름에 `q`가 들어간 다른 파라미터가 생기면 그 값도 가려집니다. 지금 쓰는 파라미터 중에는 없습니다.
