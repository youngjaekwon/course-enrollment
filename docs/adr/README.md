# ADR (Architecture Decision Records)

되돌리기 어렵거나 나중에 이유를 다시 물을 만한 결정을 주제별로 기록합니다. ADR 하나에는 그 주제에서 지금 유효한 결정만 있습니다. 운영 규칙은 [0001 결정 기록 방식](0001-record-decisions-as-adr.md)에 있습니다.

## 색인

### 기록과 작업 방식

| 번호 | 주제 | 요점 |
|---|---|---|
| [0001](0001-record-decisions-as-adr.md) | 결정 기록 방식 | 주제마다 ADR 하나, 결정이 바뀌면 그 ADR을 고침 |
| [0002](0002-development-order.md) | 개발 순서 | 백엔드, 디자인 시스템(DESIGN.md), 화면 순서로 개발 |
| [0003](0003-parallel-worktrees.md) | 병렬 작업 | 이슈마다 worktree, compose 프로젝트와 포트를 분리 |

### 구조와 검사

| 번호 | 주제 | 요점 |
|---|---|---|
| [0004](0004-server-rendering-and-api.md) | 화면과 API 구성 | 서버 렌더링 템플릿, 부분 갱신은 fetch와 DRF API, 빌드 도구 없음 |
| [0005](0005-code-structure.md) | 코드 구조 | 앱 의존 방향과 앱 안 레이어를 import-linter로 강제, 공용 코드는 common |
| [0006](0006-static-checks-and-ci.md) | 정적 검사와 CI | make check 하나로 모든 검사, 주석 금지, 규칙 예외는 설정 파일에만 |

### 실행 환경과 배포

| 번호 | 주제 | 요점 |
|---|---|---|
| [0007](0007-settings-and-secrets.md) | 설정과 비밀값 | settings를 네 개로 분리, compose 비밀값은 필수 참조로만 |
| [0008](0008-runtime-environment.md) | 실행 환경 | compose 운영 형태와 개발 스택, Gunicorn gthread, 로컬 TLS는 Caddy |
| [0009](0009-async-tasks.md) | 비동기 작업 | Celery와 Redis, 커밋 뒤 큐에 넣기, beat는 하나, 스케줄은 DB에 |
| [0010](0010-file-storage.md) | 파일 저장소 | 개발은 로컬 디스크, 운영은 S3, 서명 없는 공개 읽기 주소 |
| [0011](0011-load-testing.md) | 부하 테스트 | k6를 compose 네트워크 안에서 운영 형태로 실행 |
| [0012](0012-aws-deployment.md) | AWS 배포 구조 | ECS Fargate, RDS Multi-AZ, ElastiCache, S3, SES, ALB와 크기 산정 |

### 관측성

| 번호 | 주제 | 요점 |
|---|---|---|
| [0013](0013-observability.md) | 관측성 구성 | OpenTelemetry와 Grafana 스택, 로그는 stdout에서 Alloy로, Sentry는 선택 |
| [0014](0014-personal-data-in-telemetry.md) | 관측 데이터의 개인정보 | 검색어는 모든 저장 위치에서 마스킹, 예외 메시지는 저장 위치별 기준, 로그 30일 보관 |

### API 공통

| 번호 | 주제 | 요점 |
|---|---|---|
| [0015](0015-external-identifiers.md) | 외부 식별자 | pk는 내부 전용, 교육은 슬러그, 그 밖은 uuid7 public_id |
| [0016](0016-authentication-and-permissions.md) | 인증과 권한 | 세션 인증 하나, 관리자 API는 메서드별 모델 권한, 로그인 안 하면 401 |
| [0017](0017-api-docs.md) | API 문서 | 운영은 staff만, Swagger UI는 sidecar로 직접 제공, 데코레이터는 schemas.py |
| [0018](0018-list-api-pages-and-filters.md) | 목록 API의 페이지와 조건 | 페이지 번호 방식, API별 page_size 선택지, 조건은 serializer로 검증 |

### 교육

| 번호 | 주제 | 요점 |
|---|---|---|
| [0019](0019-course-classification-and-schedule.md) | 교육 분류와 일정 | 분야는 관리자가 관리하는 모델, 난이도와 진행 방식은 선택지, 기본값 없음 |
| [0020](0020-public-course-queries.md) | 공개 교육 조회 | 모집 중인 교육만 DB에서 조회, 조건별 건수와 같은 분야 교육은 별도 API |
| [0021](0021-course-cache.md) | 교육 캐시 | 상세와 조건 없는 첫 페이지만 캐시, 커밋 뒤 무효화, TTL 10분 |
| [0022](0022-course-images.md) | 교육 이미지 | 저장할 때 16:9로 잘라 세 폭으로 줄이고, 화면은 srcset으로 선택 |

### 신청

| 번호 | 주제 | 요점 |
|---|---|---|
| [0023](0023-application-submission.md) | 신청 접수 | 교육과 이메일 조합당 신청 하나, 연락 가능 날짜는 시작일까지, 완료 화면은 별도 주소 |
| [0024](0024-request-limits-and-client-ip.md) | 요청 횟수 제한과 클라이언트 IP | 신청은 IP마다 분당 10회, 관리자 로그인은 Nginx에서 제한, 클라이언트 IP는 Nginx가 복원 |
| [0025](0025-applicant-data-retention.md) | 신청 개인정보 보관 | 삭제를 요청할 때까지 보관, admin 기록에는 public_id만 남김 |
| [0026](0026-application-management-api.md) | 신청 관리 API | 목록 조건과 상태별 건수, 1~100개 일괄 처리, 바뀐 열만 저장 |

### 메일

| 번호 | 주제 | 요점 |
|---|---|---|
| [0027](0027-mail-delivery.md) | 메일 발송과 복구 | 커밋 뒤 큐에 넣고 선점해 발송, 재시도와 재발송 스캔, 수신자 주소 거부는 다시 보내지 않음 |
| [0028](0028-mail-content.md) | 메일 본문 | HTML과 텍스트를 함께 발송, 인라인 style은 메일만의 예외, 사이트 주소는 환경변수 |

### 내보내기

| 번호 | 주제 | 요점 |
|---|---|---|
| [0029](0029-google-sheets-export.md) | Google Sheets 내보내기 | 기간 필수, 작업 큐에서 새 탭에 RAW로 기록, 일시 오류만 재시도 |
| [0030](0030-csv-export.md) | CSV 내보내기 | 연동과 상관없이 사용, 기간 필수, BOM, 수식 문자로 시작하는 값 앞에 작은따옴표 |

### 화면

| 번호 | 주제 | 요점 |
|---|---|---|
| [0031](0031-frontend-structure.md) | 화면 구현 구조 | BEM 클래스와 include 컴포넌트, 토큰 CSS, manifest로 만든 import map |
| [0032](0032-spacing-scale.md) | 간격 눈금 | 16px까지 2px, 그 위는 4px 단계의 간격 토큰 |
| [0033](0033-course-list-screen.md) | 교육 목록 화면 | 서버가 첫 화면을 그리고, 화면에 보일 값은 목록 API가 계산 |
| [0034](0034-application-management-screen.md) | 신청 관리 화면 | 표는 JS가 그리고, 모바일은 같은 표를 카드로 표시 |

### 개발 데이터

| 번호 | 주제 | 요점 |
|---|---|---|
| [0035](0035-dummy-data.md) | 더미 데이터 | 실행한 날 기준으로 만드는 관리 명령, 가짜 값은 Faker |

## 템플릿

새 주제는 `NNNN-kebab-case-title.md`로 만들고 위 색인에 한 줄 추가합니다. 번호는 마지막 번호 + 1입니다. 결정이 바뀌면 새 ADR을 만들지 않고 그 주제의 ADR을 고칩니다.

```markdown
# NNNN. 주제 이름

- 상태: 제안 | 승인 | 폐기
- 날짜: YYYY-MM-DD (결정을 마지막으로 바꾼 날)

## 맥락

무엇이 문제이고 어떤 제약이 있는지 씁니다.

## 결정

지금 유효한 결정과 이유를 씁니다. 결정이 여러 개면 ### 소제목으로 나눕니다.

## 검토한 대안

고르지 않은 방식과 이유를 씁니다. 바꾸기 전의 결정도 바꾼 이유와 함께 여기에 둡니다.

## 결과

이 결정의 장단점, 한계, 다시 검토할 조건을 씁니다.
```

## 정리 전 번호

ADR을 주제별로 다시 정리하기 전의 번호입니다. 옛 PR과 이슈에 적힌 번호로 지금 ADR을 찾을 때 씁니다.

| 정리 전 | 지금 |
|---|---|
| 0001 | [0001](0001-record-decisions-as-adr.md) |
| 0002 | [0004](0004-server-rendering-and-api.md) |
| 0003 | [0005](0005-code-structure.md), [0019](0019-course-classification-and-schedule.md), [0023](0023-application-submission.md) |
| 0004 | [0008](0008-runtime-environment.md) |
| 0005 | [0009](0009-async-tasks.md), [0027](0027-mail-delivery.md) |
| 0006 | [0021](0021-course-cache.md) |
| 0007 | [0013](0013-observability.md) |
| 0008 | [0002](0002-development-order.md) |
| 0009 | [0007](0007-settings-and-secrets.md) |
| 0010 | [0006](0006-static-checks-and-ci.md) |
| 0011 | [0015](0015-external-identifiers.md) |
| 0012 | [0010](0010-file-storage.md) |
| 0013 | [0005](0005-code-structure.md) |
| 0014 | [0018](0018-list-api-pages-and-filters.md) |
| 0015 | [0017](0017-api-docs.md), [0005](0005-code-structure.md) |
| 0016 | [0021](0021-course-cache.md) |
| 0017 | [0003](0003-parallel-worktrees.md) |
| 0018 | [0024](0024-request-limits-and-client-ip.md) |
| 0019 | [0026](0026-application-management-api.md), [0016](0016-authentication-and-permissions.md), [0018](0018-list-api-pages-and-filters.md) |
| 0020 | [0029](0029-google-sheets-export.md), [0007](0007-settings-and-secrets.md) |
| 0021 | [0027](0027-mail-delivery.md) |
| 0022 | [0027](0027-mail-delivery.md) |
| 0023 | [0029](0029-google-sheets-export.md) |
| 0024 | [0030](0030-csv-export.md) |
| 0025 | [0013](0013-observability.md), [0027](0027-mail-delivery.md) |
| 0026 | [0011](0011-load-testing.md), [0008](0008-runtime-environment.md) |
| 0027 | [0005](0005-code-structure.md), [0016](0016-authentication-and-permissions.md) |
| 0028 | [0025](0025-applicant-data-retention.md) |
| 0029 | [0018](0018-list-api-pages-and-filters.md) |
| 0030 | [0026](0026-application-management-api.md) |
| 0031 | [0019](0019-course-classification-and-schedule.md) |
| 0032 | [0020](0020-public-course-queries.md), [0021](0021-course-cache.md), [0023](0023-application-submission.md) |
| 0033 | [0031](0031-frontend-structure.md) |
| 0034 | [0028](0028-mail-content.md) |
| 0035 | [0014](0014-personal-data-in-telemetry.md) |
| 0036 | [0016](0016-authentication-and-permissions.md) |
| 0037 | [0018](0018-list-api-pages-and-filters.md), [0020](0020-public-course-queries.md), [0026](0026-application-management-api.md), [0014](0014-personal-data-in-telemetry.md) |
| 0038 | [0025](0025-applicant-data-retention.md) |
| 0039 | [0027](0027-mail-delivery.md) |
| 0040 | [0016](0016-authentication-and-permissions.md), [0031](0031-frontend-structure.md) |
| 0041 | [0034](0034-application-management-screen.md) |
| 0042 | [0033](0033-course-list-screen.md) |
| 0043 | [0006](0006-static-checks-and-ci.md) |
| 0044 | [0008](0008-runtime-environment.md) |
| 0045 | [0026](0026-application-management-api.md), [0029](0029-google-sheets-export.md) |
| 0046 | [0027](0027-mail-delivery.md) |
| 0047 | [0032](0032-spacing-scale.md) |
| 0048 | [0014](0014-personal-data-in-telemetry.md), [0024](0024-request-limits-and-client-ip.md) |
| 0049 | [0013](0013-observability.md) |
| 0050 | [0008](0008-runtime-environment.md) |
| 0051 | [0015](0015-external-identifiers.md) |
| 0052 | [0035](0035-dummy-data.md) |
| 0053 | [0023](0023-application-submission.md) |
| 0054 | [0022](0022-course-images.md) |
| 0055 | [0013](0013-observability.md), [0014](0014-personal-data-in-telemetry.md), [0007](0007-settings-and-secrets.md) |
| 0056 | [0012](0012-aws-deployment.md), [0024](0024-request-limits-and-client-ip.md), [0028](0028-mail-content.md) |
| 0057 | [0014](0014-personal-data-in-telemetry.md) |
| 0058 | [0005](0005-code-structure.md) |
