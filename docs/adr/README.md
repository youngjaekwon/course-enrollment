# ADR (Architecture Decision Records)

되돌리기 어렵거나 나중에 이유를 다시 묻게 될 결정은 ADR로 남깁니다. 규칙은 [0001](0001-record-decisions-as-adr.md)을 따릅니다.

## 색인

| 번호 | 제목 | 상태 |
|---|---|---|
| [0001](0001-record-decisions-as-adr.md) | 결정 기록 방식: ADR | 승인 |
| [0002](0002-ssr-templates-with-drf-api.md) | 화면은 SSR 템플릿, 데이터 교환은 DRF API | 승인, 일부 대체됨 (0013) |
| [0003](0003-app-structure-and-data-model.md) | 앱 구성, 의존 방향, 데이터 모델 | 승인, 일부 대체됨 (0013) |
| [0004](0004-runtime-environment.md) | 실행 환경: uv, Docker Compose, Nginx, Gunicorn | 승인, 일부 대체됨 (0026) |
| [0005](0005-async-tasks-and-scheduling.md) | 비동기 작업과 스케줄: Celery, django-celery-beat | 승인, 일부 대체됨 (0022) |
| [0006](0006-caching-strategy.md) | 공개 교육 데이터 캐싱 | 승인, 일부 대체됨 (0016) |
| [0007](0007-observability.md) | 관측성: OpenTelemetry와 Grafana 스택 | 대체됨 (0025) |
| [0008](0008-api-first-development-order.md) | 개발 순서: API 먼저, 화면은 DESIGN.md 이후 | 승인 |
| [0009](0009-settings-and-secrets.md) | 설정 분리와 비밀값 관리 | 승인 |
| [0010](0010-static-checks-and-ci.md) | 정적 검사와 CI | 승인 |
| [0011](0011-external-identifiers.md) | 외부 식별자: 내부 pk는 순차 정수, 교육은 한글 slug | 승인, 일부 대체됨 (0051, 0052) |
| [0012](0012-media-storage.md) | 업로드 파일 저장소: 개발은 로컬 디스크, 운영은 S3 | 승인 |
| [0013](0013-model-queries-and-serializers.md) | 앱 내부 레이어: 조회 조건은 모델에 두고 serializers를 나눔 | 승인 |
| [0014](0014-api-pagination.md) | API 페이지네이션: 페이지 번호 방식을 기본값으로 | 승인, 일부 대체됨 (0016, 0029, 0032) |
| [0015](0015-api-docs.md) | API 문서: 운영은 staff 전용, Swagger UI 정적 파일은 직접 서빙 | 승인 |
| [0016](0016-course-cache-keys.md) | 교육 캐시: 목록은 키 하나, 상세는 slug별 키, 커밋 뒤 무효화 | 승인, 일부 대체됨 (0032) |
| [0017](0017-parallel-worktrees.md) | 병렬 작업: worktree마다 compose 프로젝트와 포트를 나눔 | 승인 |
| [0018](0018-application-abuse-prevention.md) | 신청 남용 방지: IP별 분당 10회 제한과 honeypot | 승인, 일부 대체됨 (0048, 0056) |
| [0019](0019-admin-application-api.md) | 관리자 신청 API: 세션 인증만 받고, 필터는 serializer로 검증 | 승인, 일부 대체됨 (0036, 0037, 0040) |
| [0020](0020-google-sheets-export.md) | Google Sheets 내보내기: 선택 연동, 내보낼 때마다 새 탭, 지금은 동기 처리 | 승인, 일부 대체됨 (0023) |
| [0021](0021-confirmation-mail-recovery.md) | 확인 메일 유실 대비: 미발송 재발송 스캔 | 승인, 일부 대체됨 (0039) |
| [0022](0022-reminder-mail-schedule.md) | 연락일 안내 메일: 당일 08~18시 매시 스캔 | 승인 |
| [0023](0023-sheets-export-task.md) | Google Sheets 내보내기를 작업 큐로: 내보내기 기록과 일시 오류 재시도 | 승인, 일부 대체됨 (0045) |
| [0024](0024-csv-export.md) | CSV 내보내기: 별도 경로, 연동과 상관없이 사용, 수식 차단 | 승인 |
| [0025](0025-observability-pipeline.md) | 관측성 구성: OTLP는 Collector로, 로그는 컨테이너 stdout을 Alloy로 | 승인, 일부 대체됨 (0039) |
| [0026](0026-load-testing.md) | 부하 테스트: k6를 compose 네트워크 안에서 실행 | 승인 |
| [0027](0027-shared-common-package.md) | 앱이 함께 쓰는 코드: 의존 방향 맨 아래의 `common` 패키지 | 승인, 일부 대체됨 (0036) |
| [0028](0028-personal-data-retention.md) | 개인정보 수집과 보관: 신청은 삭제를 요청할 때까지 보관 | 승인 |
| [0029](0029-page-size-choices.md) | 페이지 크기: API마다 정한 값 중에서 고름 | 승인 |
| [0030](0030-admin-bulk-actions-and-status-counts.md) | 관리자 신청 일괄 처리와 상태별 건수: 별도 API, 하나라도 없으면 전체 거부 | 승인, 일부 대체됨 (0045) |
| [0031](0031-course-classification-and-schedule.md) | 교육 분류와 일정: 분야는 관리자가 관리하는 모델, 기존 교육의 분류는 비워 둠 | 승인, 일부 대체됨 (0052) |
| [0032](0032-course-list-queries.md) | 교육 목록 조회: 모집 중인 교육을 DB에서 거르고, 조건 없는 첫 페이지만 캐시 | 승인 |
| [0033](0033-frontend-structure.md) | 화면 구현 구조: 클래스와 include 컴포넌트, 토큰 CSS, manifest로 만든 import map | 승인, 일부 대체됨 (0040) |
| [0034](0034-mail-content.md) | 메일 본문: HTML과 텍스트를 함께 보내고, 문의처와 사이트 주소는 settings에 둠 | 승인 |
| [0035](0035-redact-search-in-logs-and-traces.md) | 접근 로그와 트레이스의 검색어 가리기: 남기는 곳마다 `search` 값만 가림 | 승인, 일부 대체됨 (0037, 0048) |
| [0036](0036-admin-api-model-permissions.md) | API 인증과 관리자 권한: 기본 인증은 세션 하나, 관리자 뷰마다 필요한 모델 권한을 확인 | 승인 |
| [0037](0037-list-filter-input.md) | 목록 필터 입력: 빈 값과 중복 값은 빼고, 정렬과 검색도 필터 serializer로 검증 | 승인 |
| [0038](0038-application-admin-log-repr.md) | admin 기록의 신청 표시: `public_id`만 남기고, 쌓인 기록은 정리하지 않음 | 승인 |
| [0039](0039-permanent-mail-rejection.md) | 메일 서버 오류: 받는 주소 거절은 다시 보내지 않고, 예외에는 종류와 응답 코드만 남김 | 승인, 일부 대체됨 (0046) |
| [0040](0040-manage-access-401-and-page-permissions.md) | 관리 화면 접근: 로그인하지 않은 API 요청은 401, 화면은 API와 같은 권한으로 막음 | 승인 |
| [0041](0041-admin-application-list-screen.md) | 관리자 신청 목록 화면: 표는 처음부터 JS가 그리고, 모바일은 같은 표를 카드로 바꿈 | 승인 |
| [0042](0042-course-list-screen.md) | 교육 목록 화면: 서버가 첫 화면을 그리고, 화면에 보일 값은 목록 API가 계산함 | 승인 |
| [0043](0043-frontend-lint-and-format.md) | 화면 코드 린트와 포맷: JS·CSS는 Biome, 템플릿은 djLint | 승인 |
| [0044](0044-local-tls-for-production-form.md) | 운영 형태의 로컬 TLS: Caddy가 ALB 대신 TLS를 끝내고, 주소는 127.0.0.1 | 승인, 일부 대체됨 (0056) |
| [0045](0045-changed-columns-and-unfinished-exports.md) | 신청 저장은 바뀐 열만 쓰고, 내보내기는 탭 이름이 겹치면 재시도하고 30분 뒤 끝냄 | 승인 |
| [0046](0046-mail-rejection-record.md) | 받는 주소 거절 기록: 메일마다 거절 시각을 두고, 발송 시각은 비움 | 승인 |
| [0047](0047-spacing-scale-half-steps.md) | 간격 눈금: 16px까지는 2px 단계를 두고, 체크박스 강조 크기를 토큰으로 둠 | 승인 |
| [0048](0048-metric-labels-error-log-and-attempt-limits.md) | 메트릭 라벨과 error 로그의 주소 가리기, 로그인과 신청 시도 제한 | 승인 |
| [0049](0049-celery-task-runtime-buckets.md) | Celery 작업 실행 시간 히스토그램: Celery를 직접 계측하고 초 단위 구간 경계를 씀 | 승인 |
| [0050](0050-gunicorn-gthread-workers.md) | Gunicorn: gthread worker, worker 수는 `WEB_CONCURRENCY`, fork 뒤 앱 로드 | 승인 |
| [0051](0051-course-slug-entered-by-operator.md) | 교육 slug: 만들 때 운영자가 정할 수 있고, 비우면 제목으로 만듦 | 승인, 일부 대체됨 (0052) |
| [0052](0052-dummy-data-command.md) | 더미 데이터: 실행한 날 기준으로 만드는 관리 명령, 가짜 값은 Faker | 승인 |
| [0053](0053-contact-date-range-and-apply-done-address.md) | 연락 가능 날짜는 교육 시작일까지, 신청 완료 화면은 따로 주소를 둠 | 승인 |
| [0054](0054-course-image-variants.md) | 교육 이미지: 저장할 때 16:9로 잘라 줄인 파일을 따로 만들고, 화면은 `srcset`으로 고름 | 승인 |
| [0055](0055-sentry-error-reporting.md) | Sentry 선택 연동: settings에서 켜고, 개인정보는 SDK가 보내기 전에 막음 | 승인 |
| [0056](0056-aws-deployment-architecture.md) | AWS 배포 구조: ECS Fargate, 앞단 프록시 뒤의 Nginx는 real_ip로 클라이언트 IP를 되살림 | 승인 |
| [0057](0057-personal-data-in-logs-traces-and-error-reports.md) | 로그, 트레이스, 오류 보고의 개인정보 기준: 저장 위치별로 예외 메시지를 다루고, 로그는 30일 보관 | 승인 |
| [0058](0058-screen-links-across-apps.md) | 화면이 가리키는 다른 앱의 주소는 의존 방향을 따지지 않음 | 승인 |

## 템플릿

새 ADR은 `NNNN-kebab-case-title.md`로 만들고, 위 색인에 한 줄 추가합니다. 번호는 마지막 번호 + 1입니다. 본문은 존댓말(합니다체)로 씁니다.

```markdown
# NNNN. 제목

- 상태: 제안 | 승인 | 승인, <바뀐 부분>은 대체됨 (NNNN) | 대체됨 (NNNN) | 폐기
- 날짜: YYYY-MM-DD

## 맥락

무엇이 문제이고 어떤 제약이 있는지 적습니다.

## 결정

무엇을 하기로 했는지 적습니다.

## 검토한 대안

무엇을 검토했고 왜 고르지 않았는지 적습니다.

## 결과

이 결정으로 쉬워지는 것, 어려워지는 것, 나중에 다시 볼 조건을 적습니다.
```
