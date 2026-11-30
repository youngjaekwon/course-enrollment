# 0026. 부하 테스트: k6를 compose 네트워크 안에서 실행

- 상태: 승인
- 날짜: 2026-11-30

## 맥락

- 교육 조회(캐시 적중)와 신청 생성을 운영 형태(`compose.yml`, Nginx → Gunicorn, production 설정)로 부하 테스트하고, 저장소의 스크립트와 명령 한 줄로 다시 돌릴 수 있어야 합니다(#18).
- 신청 생성에는 IP별 분당 10회 제한이 있습니다([ADR 0018](0018-application-abuse-prevention.md)). Nginx가 `X-Forwarded-For` 끝에 직접 본 주소를 붙이고 DRF는 그 값을 쓰므로, 한 곳에서 보내는 부하는 대부분 429를 받고 헤더로 IP를 바꿔 피할 수도 없습니다.
- production 설정은 http 요청을 https로 리다이렉트합니다. Nginx가 `X-Forwarded-Proto`를 자기 접속의 `$scheme`(http)으로 덮어써서, 앞에 TLS를 끝내는 프록시가 있어도 모든 요청이 301을 받았습니다. [ADR 0004](0004-runtime-environment.md)는 이 수정을 AWS 배포 때 하기로 미뤄 두었습니다.

## 결정

- 도구는 k6입니다. `grafana/k6` 이미지를 compose의 `loadtest` 프로필 서비스로 두고, 같은 네트워크에서 `http://nginx`로 보냅니다. 스크립트는 `loadtest/`에 둡니다.
- k6는 TLS를 끝낸 프록시처럼 `Host: localhost`와 `X-Forwarded-Proto: https`를 붙입니다. Nginx는 `X-Forwarded-Proto`를 받은 그대로 넘기도록 지금 바꿉니다(ADR 0004에서 M7로 미뤘던 수정). 헤더가 없으면 지금처럼 https로 리다이렉트됩니다.
- 시나리오마다 목표 구간과 stress 구간을 둡니다. 목표 구간은 정한 부하를 1분 유지하고 thresholds로 통과 여부를 판정합니다. stress 구간은 2분 동안 부하를 올려 무너지는 지점을 찾고, 판정하지 않습니다. 요청 수를 일정하게 넣는 arrival-rate 실행기를 써서 서버가 느려져도 부하가 줄지 않게 합니다.
- 신청 생성은 두 실행으로 나눕니다.
  - 제한 확인(`apply-limit.js`): 기본 제한 그대로 한 IP에서 11번 보내, 10번째까지 받고(같은 이메일은 400) 11번째에 429와 `Retry-After`를 받는지 확인합니다.
  - 처리량(`apply-throughput.js`): `APPLICATION_CREATE_THROTTLE_RATE`로 제한을 사실상 풀고 잽니다. 제한 검사(Redis 조회와 기록)는 그대로 돌아서 그 비용은 결과에 들어갑니다. 기본값은 분당 10회이고, 이 변수는 이 실행에서만 바꿉니다.
- 실행 방법과 목표 수치는 [docs/load-testing.md](../load-testing.md)에 두고, 실행 결과와 발견한 문제는 PR과 이슈에 남깁니다. 결과는 실행한 커밋과 기계에 묶인 값이라 저장소에 두면 곧 낡습니다.

## 검토한 대안

- **Locust**: 앱과 같은 Python이지만, 부하 생성기 자체가 GIL 때문에 CPU를 많이 써서 높은 요청 수를 내려면 worker를 여러 개 띄워야 합니다.
- **JMeter, Gatling**: 시나리오가 XML이나 Scala/Java 코드라 리뷰하기 어렵고, 실행 환경이 무겁습니다.
- **wrk, hey, ab**: 가볍지만 요청마다 다른 본문, 응답 검사, 통과 기준(thresholds)을 쓰기 어렵습니다.
- **호스트에 k6 설치**: 사람마다 설치해야 하고, `localhost:<HTTP_PORT>`로 보내도 Host 헤더와 프록시 헤더 문제는 같습니다.
- **처리량 실행에서 제한을 두고 여러 IP로 보내기**: 로컬에서 출발 IP를 여럿 만들기 어렵습니다.
- **Nginx를 건너뛰고 Gunicorn에 바로 보내기**: 리다이렉트는 피하지만, Nginx 구간(연결 처리, 프록시 헤더)이 결과에서 빠집니다. 실제로 첫 실행에서 찾은 병목 하나(#58)가 이 구간에 있었습니다.

## 결과

- `docker compose -f compose.yml run --rm k6 run <스크립트>` 한 줄로 다시 돌릴 수 있습니다. `run`이 web을 그 실행의 환경변수로 다시 만듭니다.
- k6가 앱과 같은 Docker VM의 CPU를 나눠 쓰므로 수치는 변경 전후 비교용이고, 운영 용량을 뜻하지 않습니다.
- 부하 테스트로 만든 신청과 확인 메일이 로컬 DB와 Mailpit에 남습니다. 이메일은 `k6-`로 시작합니다.
- Nginx가 클라이언트가 보낸 `X-Forwarded-Proto`를 믿으므로, 운영에서는 Nginx 앞에 TLS를 끝내는 프록시(ALB 등)를 두어야 합니다. 배포 구성은 #20에서 정합니다.
