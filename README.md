# course-enrollment

교육 소개부터 신청 접수, 신청 관리까지 제공하는 교육 신청 서비스입니다. 백엔드는 Django 5.2, DRF, PostgreSQL, Celery로, 프론트엔드는 Django 템플릿과 Vanilla JS로 구현했습니다.

## 실행 방법

Docker와 Docker Compose가 필요합니다.

```bash
scripts/create-env.sh
docker compose -f compose.yml up -d --build --wait
docker compose -f compose.yml exec web python manage.py createsuperuser
docker compose -f compose.yml exec web python manage.py create_dummy_data
```

- `create-env.sh`: `.env.example`을 바탕으로 `.env`를 생성하고 비밀값을 무작위로 채웁니다.
- `compose.yml`: 운영 환경과 같은 구성(Caddy → Nginx → Gunicorn, production 설정)으로 실행합니다.
- `create_dummy_data`: 교육 약 160개와 신청 약 5,000건의 더미 데이터를 생성합니다.

접속 주소는 [주요 기능](#주요-기능) 표를 참고하세요. 처음 접속하면 브라우저에 인증서 경고가 표시되는데, 무시하고 진행하면 됩니다. 이미지가 표시되지 않으면 https://127.0.0.1:8333/ 에서도 같은 방법으로 진행합니다.

로컬에서는 메일을 실제로 보내지 않습니다. 신청서에 어떤 이메일 주소를 적어도 메일은 모두 Mailpit(http://127.0.0.1:8025/)으로 들어갑니다.

종료할 때는 `docker compose -f compose.yml down`을 실행하고, 데이터까지 삭제하려면 `-v` 옵션을 추가합니다.

### 외부 연동 (선택)

`.env`에 아래 값을 설정하고 다시 실행하면 활성화됩니다.

| 연동 | `.env` 키 | 값 |
|---|---|---|
| Google Sheets 내보내기 | `GOOGLE_SERVICE_ACCOUNT_JSON` | 서비스 계정 JSON 키(한 줄로 변환해 작은따옴표로 감쌈) |
| | `GOOGLE_SHEETS_SPREADSHEET_ID` | 스프레드시트 ID(서비스 계정에 편집 권한 공유) |
| Sentry | `SENTRY_DSN` | Sentry 프로젝트 DSN |

## 주요 기능

| 화면 | 주소 | 기능 |
|---|---|---|
| 교육 목록 | https://127.0.0.1:8000/ | 분야·난이도·진행 방식 필터, 검색, 정렬 |
| 교육 소개 | 교육 목록에서 선택 | 교육 일정, 커리큘럼, 관련 교육 |
| 신청 | 교육 소개의 "신청하기" | 신청서 제출, 접수 확인 메일 발송, 중복·자동 신청 차단 |
| 신청 관리 | https://127.0.0.1:8000/manage/ | 상태별 현황, 필터·검색, 상태·메모 수정, 일괄 처리, CSV·Google Sheets 내보내기 |
| 내보내기 기록 | https://127.0.0.1:8000/manage/exports/ | Google Sheets 내보내기 이력 |
| Django admin | https://127.0.0.1:8000/admin/ | 교육·분야·커리큘럼 관리, 메일 발송 일정 변경 |
| API 문서 | https://127.0.0.1:8000/api/docs/ | Swagger UI(관리자 로그인 필요) |
| 메일함(Mailpit) | http://127.0.0.1:8025/ | 접수 확인 메일(신청 즉시), 연락일 안내 메일(연락일 당일 8~18시, 매시 정각) |
| 모니터링(Grafana) | http://127.0.0.1:3000/ | 요청 수·응답 시간·메일 처리량 대시보드, 로그, 트레이스 |

## 기술 스택

| 기술 | 선택 이유 |
|---|---|
| Django 템플릿 + Vanilla JS | 화면 수가 적어 별도 빌드 도구 없이 개발할 수 있고, 서버 렌더링으로 초기 로딩이 빠릅니다. |
| DRF + drf-spectacular | 코드에서 API 문서를 자동으로 생성합니다. |
| Celery + django-celery-beat | 메일 발송이 실패하면 재시도하고, 발송 일정을 admin에서 변경할 수 있습니다. |
| Redis | 캐시, 요청 제한, 작업 큐를 하나의 저장소로 처리합니다. |
| S3, SeaweedFS(로컬) | 서버를 증설하거나 교체해도 파일이 유지되며, 로컬에서도 동일한 S3 API를 사용합니다. |
| Nginx + Gunicorn | 정적 파일 서빙과 로그인 시도 제한을 Nginx에서 처리합니다. |
| Caddy(로컬) | 로컬 운영 구성에서 ALB 대신 TLS를 처리해 운영과 같은 HTTPS 환경을 만듭니다. |
| OpenTelemetry + Grafana 스택 | 표준 계측 방식으로 로그, 트레이스, 메트릭을 한곳에서 확인합니다. |
| k6 | 시나리오와 성공 기준을 스크립트로 정의하고, 적은 자원으로 높은 부하를 생성합니다. |

기술 결정의 상세 배경은 [docs/adr](docs/adr/README.md)에 정리했습니다.

## 배포 계획

AWS 서울 리전의 ECS Fargate를 기준으로 설계했습니다. 상세 내용은 [ADR 0056](docs/adr/0056-aws-deployment-architecture.md)을 참고하세요.

```mermaid
flowchart LR
  user([사용자]) --> alb[ALB] --> web["web<br>Nginx + Gunicorn"]
  web --> rds[(RDS PostgreSQL)]
  web --> cache[(ElastiCache)]
  web --> s3[(S3)]
  beat[Celery beat] --> cache --> worker[Celery worker] --> ses[SES]
```

**예상 트래픽**

교육 20개, 교육당 신청자 100명을 기준으로 회차당 신청은 2,000건입니다. 이 중 절반이 모집 시작 후 10분 안에 몰리고, 최대 부하는 그 평균의 3배로 가정했습니다.

| | 예상 최대 부하 | [부하 테스트](docs/load-testing.md) 결과 |
|---|---|---|
| 신청 | 5건/s | 335건/s |
| 조회 | 100 req/s | 1,793 req/s |

부하 테스트는 CPU 10개 환경에서 진행했습니다. 측정값을 절반으로 보수적으로 잡아도 web 인스턴스 하나로 예상 최대 부하를 처리할 수 있습니다.

**구성과 규모**

| 구성 요소 | AWS | 규모 | 이유 |
|---|---|---|---|
| web | ECS Fargate | 0.5 vCPU × 2 | 한 개로 충분하지만, 장애나 배포 중에도 서비스가 중단되지 않도록 두 AZ에 하나씩 배치합니다. |
| Celery worker | ECS Fargate | 0.5 vCPU × 1 | 메일 발송은 대부분 응답 대기 시간이라 CPU 사용량이 적습니다. |
| Celery beat | ECS Fargate | 0.25 vCPU × 1 | 예약 작업이 중복 실행되지 않도록 하나만 실행합니다. |
| DB | RDS PostgreSQL | db.t4g.micro, Multi-AZ | 부하는 작지만 데이터를 보관하는 유일한 저장소이므로 이중화합니다. |
| 캐시·작업 큐 | ElastiCache(Valkey) | cache.t4g.micro × 1 | 장애가 발생해도 캐시는 다시 채워지고, 메일은 재발송 작업으로 복구됩니다. |
| 파일 | S3 | | |
| 메일 | SES | | |
| TLS, 도메인, 비밀값 | ACM, Route 53, Secrets Manager | | |

**확장 기준**

- web CPU 사용률이 60%를 넘으면 최대 4개까지 자동으로 확장합니다.
- 실제 트래픽이 예상치의 4배를 넘거나 DB 연결 수가 한도에 근접하면 규모를 재산정합니다.

## AI 활용

Claude Code를 사용해 개발했으며, 역할은 다음과 같이 나눴습니다.

- **AI**: 코드·테스트·문서 작성, 실행 결과 확인
- **사람**: 이슈 범위 정의, 설계 결정, PR 검토와 머지

### 작업 흐름

```mermaid
flowchart LR
  issue[이슈] --> worktree[worktree] --> commit[커밋] --> pr[PR] --> ci[CI] --> merge[머지]
  merge -. 단계 종료 .-> garden[가드닝] -.-> issue
```

1. **이슈**: 작업 단위입니다. 이슈 하나 또는 연관된 이슈 묶음을 PR 하나로 처리합니다.
2. **worktree**: 이슈마다 별도의 Claude Code 세션을 실행해 여러 이슈를 병렬로 진행합니다.
3. **구현·검사**: 규칙 문서에 따라 구현하고, 훅과 `make check`로 검사합니다.
4. **PR**: 실제 동작 확인 결과를 기록하고, CI 통과 후 사람이 검토해 머지합니다.
5. **가드닝**: 단계가 끝날 때마다 코드와 문서를 정리합니다.

### 하네스 구성

AI는 코드를 빠르게 작성하지만, 세션마다 맥락이 초기화되고 기존 코드의 방식을 그대로 따르는 경향이 있습니다. 이로 인한 문제를 다음 장치로 방지했습니다.

| 문제 | 장치 |
|---|---|
| 세션마다 반복되는 규칙 설명 | 세션 시작 시 읽는 규칙 문서: [CLAUDE.md](CLAUDE.md)(작업 규칙), [docs/frontend.md](docs/frontend.md)(화면), [docs/testing.md](docs/testing.md)(테스트), [DESIGN.md](DESIGN.md)(디자인), [docs/adr](docs/adr/README.md)(결정) |
| 동시 작업 시 개발 스택과 DB 충돌 | [`/worktree`](.claude/skills/worktree/SKILL.md) skill: 이슈별 worktree, 개발 스택, 포트, DB 분리 |
| 린트 위반, 검사 우회, 검사 없는 작업 종료 | [Claude Code 훅](.claude/hooks/): 수정 후 ruff 실행, git 훅 우회 차단, 작업 종료 전 `make check` |
| 사람이 모든 코드를 직접 검토하기 어려움 | [pre-commit](.pre-commit-config.yaml)(ruff, Biome, djLint, gitleaks), [`make check`](Makefile)(린트, 타입, 의존 방향, 테스트, Django 검사), [CI](.github/workflows/ci.yml) |
| 테스트 통과만으로는 실제 동작을 보장할 수 없음 | [PR 템플릿](.github/pull_request_template.md): 실제 요청·응답, 화면, 로그 기록 |
| 세션마다 같은 문제를 다르게 해결하고, 이후 세션이 이를 답습함 | [`/garden`](.claude/skills/garden/SKILL.md) skill: 단계별 코드·문서 정리(아래 가드닝) |

### 가드닝

단계가 끝나면 다음 단계에서 이전 코드를 참고하기 전에 코드와 문서를 정리했습니다.

- **점검**: 저장소 전체 감사, 앱별 코드 리뷰, 화면 코드 리뷰, 문서 리뷰
- **정리**: 사람이 선택한 항목 중 동작에 영향이 없는 것만 수정합니다. `make check` 통과와 정리 전후 OpenAPI 스키마 비교로 동작이 바뀌지 않았는지 확인합니다.
- **분리**: 버그나 보안 문제처럼 동작 변경이 필요한 항목은 별도 이슈로 분리해 처리했습니다.
- **원칙**: 같은 지적이 반복되면 문서에 규칙을 추가하기보다 구조 개선이나 정적 검사로 방지합니다.

| 회차 | 시점 | 발견 | 수정 | 이슈로 분리 | 보류 |
|---|---|---|---|---|---|
| 1 ([#55](https://github.com/youngjaekwon/course-enrollment/issues/55), [PR #62](https://github.com/youngjaekwon/course-enrollment/pull/62)) | 앱 4개 개발 후 | 14 | 12 | 2 | 0 |
| 2 ([#83](https://github.com/youngjaekwon/course-enrollment/issues/83), [PR #96](https://github.com/youngjaekwon/course-enrollment/pull/96)) | 화면 개발 전 | 46 | 27 | 10 | 9 |
| 3 ([#100](https://github.com/youngjaekwon/course-enrollment/issues/100), [PR #118](https://github.com/youngjaekwon/course-enrollment/pull/118)) | 화면 테스트 전 | 42 | 12 | 18 | 12 |
| 4 ([#127](https://github.com/youngjaekwon/course-enrollment/issues/127), [PR #143](https://github.com/youngjaekwon/course-enrollment/pull/143)) | 마무리 전 | 34 | 28 | 6 | 0 |

## 개발 환경

개발 환경에는 Python 3.14와 [uv](https://docs.astral.sh/uv/)가 추가로 필요합니다. 운영 구성이 실행 중이라면 먼저 종료합니다.

```bash
make setup
make up
make check
```

`make setup`은 의존성과 git 훅을 설치하고, `make up`은 http://localhost:8000/ 에서 개발 스택을 실행합니다. `make check`는 전체 검사를 실행합니다.
