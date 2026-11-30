# 부하 테스트

k6로 운영 형태(Nginx → Gunicorn, production 설정)에 부하를 겁니다. 도구와 실행 방식은 [ADR 0026](adr/0026-load-testing.md)을 따릅니다.

## 실행

운영 형태로 띄우고 샘플 교육을 넣습니다.

```bash
docker compose -f compose.yml up --detach --build --wait
docker compose -f compose.yml exec web python manage.py loaddata sample_courses
```

| 시나리오 | 명령 |
|---|---|
| 1. 교육 목록·상세 조회 | `docker compose -f compose.yml run --rm k6 run browse.js` |
| 2-1. 신청 제한 확인(중복, 분당 10회) | `docker compose -f compose.yml run --rm k6 run apply-limit.js` |
| 2-2. 신청 처리량 | `APPLICATION_CREATE_THROTTLE_RATE=1000000/minute docker compose -f compose.yml run --rm k6 run apply-throughput.js` |

- `run`은 web을 그 실행의 환경변수로 다시 만듭니다. 2-2 뒤에 변수 없이 다른 시나리오를 돌리면 web이 기본 제한(분당 10회)으로 돌아옵니다.
- 2-1은 1분 안에 같은 IP에서 보낸 신청이 없어야 통과합니다. 2-2 직후라면 1분 기다립니다.
- 결과는 Grafana(`course-enrollment` 대시보드)에서 요청 수, 응답 시간, 메일 처리량과 함께 봅니다.

## 목표 수치

모집을 공개한 직후 요청이 몰리는 상황을 가정한 값입니다. 실제 트래픽 자료가 생기면 다시 정합니다.

| 시나리오 | 목표 구간 부하 | 기준 |
|---|---|---|
| 교육 목록·상세 | 초당 50회 반복(목록과 상세 각 1번, 초당 100요청), 1분 | 목록·상세 p95 200ms 미만, 실패 1% 미만 |
| 신청 생성 | 초당 20건, 1분 | p95 500ms 미만, 실패 1% 미만 |

목표 구간 뒤 stress 구간에서 2분 동안 조회는 초당 1000회 반복, 신청은 초당 400건까지 올려 무너지는 지점을 찾습니다.
