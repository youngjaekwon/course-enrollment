# 0056. AWS 배포 구조: ECS Fargate, 앞단 프록시 뒤의 Nginx는 real_ip로 클라이언트 IP를 되살림

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 운영은 AWS를 전제로 합니다([ADR 0012](0012-media-storage.md)). 이 ADR은 AWS를 어떤 구조와 크기로 쓸지 정합니다. Terraform 같은 IaC는 실제로 배포할 때 작성합니다.
- 예상 트래픽은 동시에 진행하는 교육 20개, 교육마다 신청자 약 100명입니다. 한 회차에 신청이 약 2,000건 들어옵니다.
- #18 부하 테스트는 CPU 10개인 Docker VM 하나에서 운영 형태로 쟀습니다(PR #125).
  - 신청: Gunicorn worker 4개에서 최대 335건/s입니다. 신청 한 건에 4.6ms가 들고, 대부분 Python 처리입니다. 이때 CPU는 web 226%, Celery worker 242%, DB 182%였습니다.
  - 조회: 최대 1,793 req/s입니다. 부하 중 목록 API의 서버 처리 시간은 평균 1.91ms였습니다.
- Nginx 앞에 ALB나 Caddy 같은 프록시가 하나 더 있으면, Nginx와 Django가 보는 접속 주소가 그 프록시 주소가 됩니다. 그러면 신청 제한([ADR 0018](0018-application-abuse-prevention.md))과 로그인 제한([ADR 0048](0048-metric-labels-error-log-and-attempt-limits.md))이 모든 사용자를 한 IP로 셉니다.
  - 운영 형태 compose에서 확인했습니다. 컨테이너 두 개가 Caddy를 거쳐 신청을 보냈습니다. 첫 컨테이너가 10번을 쓰자, 두 번째 컨테이너는 첫 요청부터 429를 받았습니다.

## 결정

**트래픽 계산**

모집을 연 직후가 가장 붐빈다고 보고, 다음을 가정합니다.

- 한 회차 신청의 절반(1,000건)이 모집을 연 뒤 10분 안에 들어옵니다.
- 가장 붐비는 순간은 그 10분 평균의 3배입니다.
- 방문자는 신청자의 2배입니다. 신청하지 않고 둘러보기만 하는 사람을 넣은 수입니다.
- 방문자 한 명은 Django에 요청(화면, API)을 10번 보냅니다. 정적 파일은 Nginx가 바로 응답하므로 세지 않습니다.

| | 10분 평균 | 최대 | 부하 테스트 목표([docs/load-testing.md](../load-testing.md)) |
|---|---|---|---|
| 신청 생성 | 1,000건 / 600초 ≈ 1.7건/s | 약 5건/s | 20건/s |
| 교육 조회 | 2,000명 × 10회 / 600초 ≈ 33 req/s | 약 100 req/s | 100 req/s |
| 접수 확인 메일 | 약 1.7통/s | 약 5통/s | |

- 메일은 회차마다 접수 확인 메일 약 2,000통과 연락일 당일 안내 메일([ADR 0022](0022-reminder-mail-schedule.md)) 최대 2,000통을 보냅니다.
- 가장 많이 보내는 날은 모집을 연 날입니다. 접수 확인 메일 약 2,000통에 그날이 연락일인 신청의 안내 메일이 더해집니다.

**크기와 개수**

#18의 처리 시간으로 vCPU 하나가 처리할 양을 구합니다. 다른 컨테이너와 VM을 나눠 쓴 측정이므로 절반만 믿습니다.

- 신청: 한 건에 4.6ms이므로 vCPU 하나에 약 200건/s입니다. 절반으로 잡아 100건/s로 봅니다.
- 조회: 서버 처리가 평균 약 2ms이므로 vCPU 하나에 약 500 req/s입니다. 절반으로 잡아 250 req/s로 봅니다.

| 구성 요소 | 선택 | 크기와 개수 | 근거 |
|---|---|---|---|
| 앱 서버(web) | ECS Fargate task 하나에 Nginx와 Gunicorn | 0.5 vCPU, 1GB, 2개. CPU 60%를 넘으면 4개까지 늘림 | task 하나가 신청 50건/s, 조회 125 req/s를 받습니다. 최대 부하(5건/s, 100 req/s)와 신청 목표(20건/s)는 task 하나로 충분합니다. 2개를 두는 것은 가용성 때문입니다. task가 죽거나 배포로 교체될 때, AZ 하나가 멈출 때도 서비스가 이어지도록 AZ 2곳에 하나씩 둡니다. `WEB_CONCURRENCY=2`입니다([ADR 0050](0050-gunicorn-gthread-workers.md)). |
| Celery worker | Fargate task | 0.5 vCPU, 1GB, 1개, `--concurrency 2` | #18에서 신청 335건/s일 때 CPU가 242%였습니다. 목표 20건/s면 vCPU 0.15 정도입니다. 메일 발송은 대부분 SES 응답을 기다리는 시간입니다. worker가 멈춰도 작업은 브로커에 남습니다. 못 보낸 접수 확인 메일은 재발송 스캔([ADR 0021](0021-confirmation-mail-recovery.md))이 다시 넣습니다. |
| Celery beat | Fargate task | 0.25 vCPU, 0.5GB, 1개 | 스케줄이 두 번 돌면 안 되므로 하나만 둡니다. 배포할 때도 새 task를 먼저 띄우지 않습니다(최소 0%, 최대 100%). |
| DB | RDS for PostgreSQL 18 | db.t4g.micro, Multi-AZ | #18에서 신청 335건/s일 때 DB CPU가 182%였습니다. 목표 20건/s면 vCPU 0.1 정도로, 기준 성능(vCPU 2개의 10%) 안입니다. 연결 수: web 최대 4개 × worker 2개 × 스레드 4개 = 32에 Celery와 release를 더해도 40개 안쪽입니다. 1GB 인스턴스의 기본 `max_connections`(`DBInstanceClassMemory/9531392`)보다 적습니다. DB는 하나뿐인 저장소라 Multi-AZ로 AZ 장애에 대비합니다. |
| 캐시·브로커 | ElastiCache for Valkey, cluster mode 끔 | cache.t4g.micro, 노드 1개 | 캐시에 두는 것은 교육 목록과 상세뿐입니다. 노드를 잃어도 캐시는 다시 채워지고, 잃은 메일 작업은 재발송 스캔이 다시 넣습니다. Serverless와 cluster mode는 DB 0만 쓰는데, 브로커는 DB 1을 씁니다. |
| 파일 | S3 | 버킷 1개, 객체 읽기만 공개 | ADR 0012대로 둡니다. CloudFront 없이 버킷 주소를 `AWS_S3_CUSTOM_DOMAIN`으로 씁니다. |
| 메일 | SES SMTP 인터페이스(587, STARTTLS) | 도메인 identity, DKIM, DMARC | [ADR 0039](0039-permanent-mail-rejection.md)가 smtplib 예외로 영구 거절을 가립니다. |
| TLS | ALB + ACM | ALB 1개 | ALB가 TLS를 끝내고 Nginx(80)로 넘깁니다. HTTP 요청은 HTTPS로 돌려보냅니다. 고정 세션(sticky)으로 한 사용자가 한 task를 계속 씁니다(아래 정적 파일). |
| 비밀값 | Secrets Manager | | `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, SES SMTP 자격 증명, `GOOGLE_SERVICE_ACCOUNT_JSON`을 task 정의의 `secrets`로 환경변수에 넣습니다. 앱은 지금처럼 환경변수로 읽습니다. `SENTRY_DSN`은 비밀값이 아니라 일반 환경변수로 넣습니다. |
| 도메인 | Route 53 | 호스팅 영역 1개 | ALB alias, ACM 검증, SES DKIM과 DMARC 레코드를 둡니다. |
| 네트워크 | VPC, AZ 2곳 | NAT gateway 1개, S3 gateway endpoint | public 서브넷에는 ALB와 NAT만 둡니다. task, RDS, ElastiCache는 private 서브넷에 둡니다. NAT는 AZ마다 두지 않습니다. NAT가 있는 AZ가 멈추면 메일과 Sheets 내보내기가 밖으로 나가지 못합니다. 메일은 재시도와 재발송 스캔으로 나중에 나갑니다. |
| 로그 | CloudWatch Logs | | 컨테이너 stdout을 awslogs로 보냅니다. 오류는 Sentry([ADR 0055](0055-sentry-error-reporting.md))로 봅니다. |

- 모든 task는 ARM64(Graviton)로 돌립니다. 같은 크기면 x86보다 싸고, Apple Silicon에서 빌드한 이미지를 그대로 씁니다.
- Nginx와 Gunicorn은 한 task에 둡니다.
  - compose와 같이 Nginx가 정적 파일을 바로 응답합니다.
  - 관리자 로그인 제한과 접근 로그의 검색어 가리기([ADR 0035](0035-redact-search-in-logs-and-traces.md), ADR 0048)도 그대로 씁니다.
  - 정적 파일은 task가 시작할 때 init 컨테이너가 `collectstatic`으로 task 볼륨에 만듭니다.
- 마이그레이션은 서비스를 바꾸기 전에 release task(`migrate`)를 한 번 실행해 끝냅니다. compose의 `release`와 같은 역할입니다.

```mermaid
flowchart LR
  user([사용자])
  subgraph aws[AWS 서울 리전]
    r53[Route 53]
    subgraph vpc[VPC, AZ 2곳]
      subgraph public[public 서브넷]
        alb[ALB + ACM]
        nat[NAT gateway]
      end
      subgraph private[private 서브넷]
        subgraph web[web task 2~4개]
          nginx[Nginx] --> gunicorn[Gunicorn]
        end
        worker[Celery worker]
        beat[Celery beat]
        rds[(RDS PostgreSQL<br>Multi-AZ)]
        valkey[(ElastiCache<br>Valkey)]
      end
    end
    s3[(S3 미디어)]
    ses[SES]
    secrets[Secrets Manager]
  end
  sheets[Google Sheets]
  user -- DNS --> r53
  user -- HTTPS --> alb --> nginx
  user -- 이미지 --> s3
  gunicorn --> rds
  gunicorn --> valkey
  gunicorn --> s3
  beat --> valkey
  beat --> rds
  valkey --> worker
  worker --> rds
  worker --> nat
  nat --> ses
  nat --> sheets
  secrets -. task 시작 때 .-> web
```

**SES 발송 한도**

- 샌드박스는 하루 200통, 초당 1통까지 보낼 수 있고, 확인된 주소로만 보냅니다.
  - 모집을 연 날 접수 확인 메일만 약 2,000통이 나갑니다.
  - 신청자 주소는 미리 확인할 수 없습니다.
  - 따라서 샌드박스로는 운영할 수 없습니다.
- 운영을 열기 전에 서울 리전에서 프로덕션 접근을 요청합니다. 요청서에는 다음을 적습니다.
  - 메일 종류: 신청자가 직접 신청해서 받는 접수 확인 메일과 연락일 안내 메일입니다.
  - 하루 최대 발송량: 약 4,000통입니다.
  - 반송과 수신 거부 처리 방법
- 승인 뒤 한도는 계정마다 다르게 정해집니다. 받은 한도를 위 최대 발송 속도(약 5통/s)와 비교합니다.
- 한도와 샌드박스 여부는 리전마다 따로입니다.

**운영 주소**

- `SITE_URL`은 `https://<운영 도메인>`입니다. production settings가 이미 환경변수로 받습니다.
- `DEFAULT_FROM_EMAIL`은 `아카데미 <no-reply@<운영 도메인>>`입니다.
  - 이번에 환경변수로 받게 바꿨습니다.
  - 기본값은 지금 값이라 개발과 테스트는 그대로입니다.
  - 운영 도메인을 SES identity로 확인해야 이 주소로 보낼 수 있습니다.
- HSTS의 `includeSubDomains`(production settings)가 운영 도메인의 모든 하위 도메인에 걸립니다. 그래서 HTTPS만 쓰는 도메인을 씁니다.

**앞단 프록시 뒤의 클라이언트 IP**

- Nginx가 `real_ip` 모듈로 `X-Forwarded-For`의 마지막 값을 `$remote_addr`로 되살립니다. 이 헤더는 사설 대역(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)에서 온 요청일 때만 믿습니다.
- 신뢰 대역을 환경마다 바꾸지 않습니다. Nginx에 직접 닿는 것은 앞단 프록시뿐이기 때문입니다.
  - AWS에서는 보안 그룹이 ALB만 Nginx로 보냅니다.
  - 운영 형태 compose는 Nginx 포트를 열지 않아 Caddy와 k6만 닿습니다.
- 마지막 값은 클라이언트가 위조할 수 없습니다.
  - Caddy는 신뢰하지 않는 클라이언트가 보낸 `X-Forwarded-For`를 버리고, 접속 주소로 채웁니다.
  - ALB는 받은 값 뒤에 접속 주소를 덧붙입니다.
- Nginx가 Django로 넘기는 `X-Forwarded-For`의 마지막 값도 되살린 IP가 됩니다. 그래서 Django 설정(`NUM_PROXIES = 1`, ADR 0018)은 바꾸지 않습니다.
- k6는 Nginx로 바로 보내고 `X-Forwarded-For`를 보내지 않습니다. 이 헤더가 없으면 real_ip는 주소를 바꾸지 않습니다.
- `X-Forwarded-Proto`는 Nginx가 이미 받은 값을 그대로 넘깁니다([ADR 0004](0004-runtime-environment.md)). ALB가 TLS를 끝내도 바꿀 것이 없습니다.

## 검토한 대안

- **ECS on EC2**
  - 장점: 같은 크기면 Fargate보다 월 20달러 안팎 쌉니다.
  - 단점: 인스턴스 AMI 패치와 두 단계의 확장(task 수와 인스턴스 수, capacity provider)을 직접 챙겨야 합니다. 작은 인스턴스는 ENI 수 제한 때문에 awsvpc task를 몇 개밖에 올리지 못합니다.
  - 판단: 이 규모에서는 운영 부담이 비용 차이보다 큽니다. 트래픽이 커져 비용이 가장 큰 기준이 되면 다시 봅니다.
- **EC2 한 대에 compose**
  - 장점: 지금 운영 형태를 그대로 옮길 수 있어 가장 간단합니다.
  - 단점: 서버 하나가 멈추면 서비스도 멈춥니다. 배포 중 무중단 교체와 OS 패치를 직접 해야 합니다.
- **지금 Terraform으로 작성**
  - 장점: 구조를 코드로 남깁니다.
  - 단점: 배포하지 않는 동안에는 `validate` 말고 확인할 방법이 없고, 실제 배포 때 바뀔 값이 많습니다.
  - 판단: 구조와 근거만 이 ADR에 남기고, IaC는 배포할 때 작성합니다.
- **CloudFront로 미디어 제공**
  - 장점: 캐시와 전송 비용에서 유리합니다.
  - 단점: 이미지가 작고 요청이 적은 지금은 배포, 인증서, 캐시 무효화를 더 관리해야 합니다.
  - 판단: 나중에 `AWS_S3_CUSTOM_DOMAIN`만 바꾸면 옮길 수 있습니다(ADR 0012).
- **django-ses(SES API와 task 역할)**
  - 장점: 오래 쓰는 SMTP 자격 증명이 필요 없습니다.
  - 단점: ADR 0039는 거절을 smtplib 예외로 가립니다. 이 처리를 SES API 오류에 맞춰 다시 짜야 합니다.
- **정적 파일을 S3에 두기**
  - 장점: 배포 중 새 task와 옛 task의 해시 파일이 섞이지 않습니다.
  - 단점: 운영 형태 compose와 Nginx의 정적 파일 처리까지 바꿔야 합니다.
  - 판단: 지금은 ALB 고정 세션으로 한 사용자가 한 task를 쓰게 합니다.
- **ElastiCache Serverless**
  - 장점: 노드 크기를 정하지 않아도 됩니다.
  - 단점: DB 0만 써서, DB 1을 쓰는 브로커를 옮겨야 합니다.
- **real_ip 신뢰 대역을 환경변수로 두기**
  - 장점: ALB 서브넷이나 Caddy 주소만 믿도록 좁힐 수 있습니다.
  - 단점:
    - Nginx 설정을 템플릿으로 바꿔야 합니다.
    - compose 네트워크 대역은 worktree마다 달라 고정할 수 없습니다([ADR 0017](0017-parallel-worktrees.md)).
    - Caddy가 없는 개발 스택에서는 호스트 이름(`caddy`)을 쓸 수 없습니다.

## 결과

**바로 달라지는 것**

- 운영 형태 compose에서 Caddy를 거친 신청도 클라이언트 IP별로 제한됩니다. Nginx의 관리자 로그인 제한도 같습니다.
- Nginx 접근 로그의 주소가 Caddy·ALB 주소가 아니라 클라이언트 IP가 됩니다.
- 사설망의 다른 곳에서 Nginx에 직접 닿게 열면, 그곳에서 보낸 `X-Forwarded-For`도 믿게 됩니다. Nginx 포트를 열 때는 신뢰 대역을 다시 봅니다.

**실제로 배포할 때 바꿀 것**

- **Redis**: ElastiCache의 AUTH는 전송 암호화를 요구합니다.
  - 캐시 주소는 `rediss://`로, 브로커 주소는 `rediss://…/1?ssl_cert_reqs=required`로 바꿉니다.
  - Celery는 `rediss`에 `ssl_cert_reqs`가 없으면 시작하지 않습니다.
- **메일**: SES SMTP 자격 증명을 쓰도록 `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`를 환경변수로 받습니다.
- **Nginx**:
  - 같은 task의 Gunicorn은 `127.0.0.1:8000`으로 찾습니다. 그래서 upstream을 환경마다 다르게 둡니다(공식 이미지의 템플릿).
  - ECS는 파일을 마운트하지 못하므로, 설정을 넣은 Nginx 이미지를 만듭니다.
- **헬스체크**:
  - ALB는 `Host`에 task IP를 넣어 `/healthz`를 부르므로 `ALLOWED_HOSTS`에 걸립니다.
  - Nginx가 `/healthz` 요청에만 `Host: localhost`를 넣습니다.
  - ALB 리스너는 운영 도메인 `Host`만 앱으로 보냅니다.
- **정적 파일 볼륨**: Fargate task 볼륨은 root 소유라서 `app` 사용자의 `collectstatic`이 실패합니다. Dockerfile에 같은 경로의 `VOLUME`을 둡니다.
- **프로세스 수**: Fargate는 할당한 vCPU와 상관없이 CPU가 2개로 보입니다. 그래서 Celery `--concurrency`와 `WEB_CONCURRENCY`를 직접 넣습니다.
- **비밀값**:
  - RDS가 관리하는 마스터 비밀번호는 7일마다 바뀝니다. 실행 중인 task는 시작할 때 읽은 값을 계속 쓰므로, 직접 만든 비밀번호를 Secrets Manager에 둡니다.
  - 값이 없는 시크릿을 참조하면 task가 시작하지 않습니다. Google 키는 빈 JSON(`{}`)으로 먼저 만든 뒤 실제 값을 넣습니다.
- **버킷 공개**: S3 Block Public Access에서 버킷 정책 항목 두 개를 꺼야 공개 읽기 정책을 넣을 수 있습니다.
- **배포 순서**:
  - release task의 종료 코드를 확인한 뒤 서비스를 바꿉니다.
  - 옛 task가 새 스키마로 잠시 돌므로, 마이그레이션은 이전 버전과 호환되게 만듭니다.
- **OpenTelemetry**: `OTEL_EXPORTER_OTLP_ENDPOINT`가 없으면 꺼집니다(`config/telemetry.py`). 운영에서 메트릭과 트레이스를 어디로 보낼지는 정하지 않았습니다.

**다시 볼 조건**

- 실제 트래픽이 위 가정(신청 최대 5건/s, 조회 최대 100 req/s)의 4배를 넘으면 task 크기와 개수를 다시 정합니다.
- web task의 CPU가 계속 60%를 넘어도 다시 정합니다.
- RDS 연결 수가 `max_connections`에 가까워지면 ADR 0050의 계산으로 다시 봅니다.
