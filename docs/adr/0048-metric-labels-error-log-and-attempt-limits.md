# 0048. 메트릭 라벨과 error 로그의 주소 가리기, 로그인과 신청 시도 제한

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- [ADR 0035](0035-redact-search-in-logs-and-traces.md)는 URL이 남는 곳마다 검색어를 가렸지만, 두 곳이 빠졌습니다(#110).
  - OpenTelemetry Django 계측은 요청 시간 메트릭의 `http.target`에 쿼리까지 붙은 원래 주소를 넣습니다. view를 찾았고 route가 비어 있지 않을 때만 이 값을 route로 바꿉니다.
  - 그래서 URL을 찾지 못한 요청(404, 끝 슬래시 리다이렉트)과 route가 빈 문자열인 교육 목록(`/`)은 원래 주소가 Prometheus 라벨로 남습니다. 스캐너가 보내는 임의 경로마다 시계열도 늘어납니다.
  - Nginx error 로그는 형식을 정할 수 없고, `request`, `upstream`, `referrer`에 원래 주소를 씁니다. web이 응답하지 않거나 늦을 때 직원의 검색어가 Loki로 갑니다.
- `/admin/login/`에는 시도 제한이 없습니다. 시도마다 비밀번호 해시를 계산하므로, 시도가 몰리면 web worker가 밀려 신청 폼과 교육 페이지도 느려집니다.
- 신청 throttle(DRF `ScopedRateThrottle`, [ADR 0018](0018-application-abuse-prevention.md))은 기록을 읽고, 판정하고, 다시 쓰는 세 단계로 동작합니다. 같은 IP의 동시 요청이 같은 기록을 읽고 함께 통과합니다.
  - 개발 스택에서 같은 클라이언트로 동시 30건을 보냈을 때, 제한인 10건 대신 14~25건이 통과했습니다.
  - worker를 늘리면(#57) 더 자주 일어납니다.

## 결정

**메트릭 라벨**

- 계측의 `request_hook`에서 요청 시간 메트릭의 `http.target`을 URL route로 바꿉니다. route가 빈 문자열이면 `/`로 둡니다.
- URL을 찾지 못한 요청은 메트릭에서 `http.target`을 뺍니다. route를 모를 때 `http.route`를 두지 않는 OpenTelemetry 의미 규약과 같은 방식입니다.
- span의 URL 속성은 지금처럼 검색어만 가립니다.

**로그**

- Alloy가 Loki로 보내기 전에 모든 컨테이너 로그 줄에서 `search`, `q` 값을 `[FILTERED]`로 바꿉니다(`loki.process`의 `stage.replace`).
- Nginx error 로그도 이 단계를 거칩니다. 앱이나 Nginx 접근 로그에서 가리지 못한 곳이 새로 생겨도 Loki에는 남지 않습니다.

**로그인 시도 제한**

- Nginx `limit_req`로 `POST /admin/login/`을 클라이언트 IP마다 분당 5회로 제한하고, 한꺼번에 5회까지 더 받습니다(burst). 넘으면 Nginx가 429를 반환하고 요청은 Django까지 가지 않습니다.
- GET과 다른 경로는 `map`에서 키를 비워 제한에서 뺍니다.

**신청 시도 제한**

- 시각을 1분 단위 고정 창으로 나누고 창마다 캐시 키를 둡니다. 키는 `cache.add`로 만들고 `cache.incr`(Redis `INCR`)로 셉니다. 같은 창에 동시에 온 요청도 하나씩 셉니다.
- 횟수, 범위 이름(`application_create`), 클라이언트 IP 판정은 ADR 0018과 같습니다.
- `Retry-After`는 지금 창이 끝날 때까지 남은 초입니다.

## 검토한 대안

- **메트릭 View로 `http.target` 라벨을 모두 빼기**: SDK 설정만 바꾸면 되지만, 대시보드에서 route별 요청 수와 응답 시간을 볼 수 없습니다.
- **새 HTTP 의미 규약(`OTEL_SEMCONV_STABILITY_OPT_IN=http`)으로 바꾸기**: 메트릭이 `http.route`만 쓰게 됩니다. 하지만 `url.query`가 `?` 없이 시작해서 ADR 0035의 정규식이 첫 파라미터를 가리지 못합니다(#101).
- **Nginx error 로그 수준을 `crit`로 올리기**: 검색어는 남지 않지만 502·504의 원인도 볼 수 없습니다.
- **django-axes**: 로그인 실패를 IP와 사용자별로 기록해 잠그는, 널리 쓰는 패키지입니다. 하지만 요청이 Django까지 와야 하므로 시도가 몰릴 때 web이 받는 부담은 그대로입니다. 마이그레이션과 설정도 늘어납니다.
- **django-ratelimit**: 같은 고정 창 방식입니다. 로그인은 Nginx에서 막는 편이 web 부담이 적고, 신청에 DRF의 429와 `Retry-After`를 그대로 쓰려면 어차피 throttle 클래스가 필요합니다. 이 정도 코드를 위해 의존성을 더하지 않습니다.
- **Nginx `limit_req`로 신청도 제한**: Nginx 인스턴스마다 따로 세므로 서버를 늘리면 제한도 함께 늘어납니다. ADR 0018은 여러 서버가 같은 횟수를 보도록 Redis에 둡니다.
- **첫 요청부터 1분을 세는 창**: IP마다 창 경계가 달라집니다. 하지만 Django `RedisCache.incr`는 키가 있는지 확인한 뒤 `INCR`을 보내는 두 단계입니다. 그 사이에 키가 만료되면 만료 시간이 없는 키가 새로 생기고, 그 IP는 계속 막힙니다.

## 결과

- Prometheus의 `http_target` 값은 route 수만큼으로 정해지고, 검색어가 남지 않습니다. URL을 찾지 못한 요청은 대시보드에서 `http_target` 없이 한 줄로 묶입니다.
- 계측 내부의 `request.META` 키(`opentelemetry-instrumentor-django.duration_attr_key`)에 의존합니다. 계측 버전을 올린 뒤 메트릭 라벨 테스트가 실패하면 이 부분을 다시 봅니다.
- Alloy를 거치지 않는 곳(Docker 로그 파일, `docker compose logs`)에는 Nginx error 로그의 원래 주소가 그대로 남습니다.
- 고정 창이라 창 경계 앞뒤의 짧은 시간에는 최대 두 배(20회)까지 받을 수 있습니다.
- 로그인 제한은 Nginx가 직접 본 IP로 셉니다. 운영 형태(Caddy)나 ALB 뒤에서는 `real_ip` 설정(#20)을 하기 전까지 모든 사용자가 제한 하나를 나눠 씁니다. ADR 0018의 신청 제한과 같은 한계입니다.
- 개인정보를 담는 쿼리 파라미터가 새로 생기면 Nginx `map`, `SEARCH_VALUE` 정규식과 함께 Alloy의 정규식도 고칩니다.
