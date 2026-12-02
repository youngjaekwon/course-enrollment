# 0012. AWS 배포 구조

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 운영은 AWS를 전제로 합니다. 이 ADR은 어떤 서비스를 어떤 크기로 사용할지 정합니다. Terraform 같은 IaC는 실제로 배포할 때 작성합니다.
- 예상 트래픽은 동시에 진행하는 교육 20개, 교육마다 신청자 약 100명입니다. 한 회차에 신청이 약 2,000건 들어옵니다.
- 부하 테스트는 CPU 10개인 Docker VM 하나에서 운영 형태로 측정했습니다([부하 테스트](0011-load-testing.md)).
  - 신청: Gunicorn worker 4개로 초당 최대 335건을 처리했습니다. 한 건에 4.6ms가 걸리고 대부분 Python 처리입니다. 이때 CPU 사용률은 web 226%, Celery worker 242%, DB 182%였습니다.
  - 조회: 초당 최대 1,793요청을 처리했습니다. 목록 API의 서버 처리 시간은 평균 1.91ms였습니다.

## 결정

### 트래픽 가정

모집을 시작한 직후가 가장 붐빈다고 보고 다음을 가정합니다.

- 한 회차 신청의 절반(1,000건)이 모집 시작 뒤 10분 안에 들어옵니다.
- 가장 붐빌 때의 부하는 그 10분 평균의 3배입니다.
- 방문자는 신청자의 2배이고, 한 명이 Django에 10번 요청합니다. 정적 파일은 Nginx가 바로 응답하므로 세지 않습니다.

| | 10분 평균 | 최대 | 부하 테스트 목표 |
|---|---|---|---|
| 신청 생성 | 초당 1.7건 | 초당 약 5건 | 초당 20건 |
| 교육 조회 | 초당 33요청 | 초당 약 100요청 | 초당 100요청 |
| 접수 확인 메일 | 초당 1.7통 | 초당 약 5통 | |

메일은 회차마다 접수 확인 메일 약 2,000통과 연락일 안내 메일 최대 2,000통을 보냅니다. 모집을 시작한 날에 가장 많이 보냅니다.

### 크기와 개수

측정값은 다른 컨테이너와 CPU를 공유한 상태에서 얻었으므로 절반으로 잡습니다. vCPU 하나가 신청은 초당 100건, 조회는 초당 250요청을 처리한다고 봅니다.

| 구성 요소 | 선택 | 크기와 개수 | 근거 |
|---|---|---|---|
| web | ECS Fargate task 하나에 Nginx와 Gunicorn | 0.5 vCPU, 1GB, 2개. CPU 60%를 넘으면 4개까지 확장 | task 하나로 신청 초당 50건, 조회 초당 125요청을 처리합니다. 2개는 가용성을 위해 AZ 2곳에 하나씩 둡니다. `WEB_CONCURRENCY=2` |
| Celery worker | Fargate task | 0.5 vCPU, 1GB, 1개, `--concurrency 2` | 목표 부하에 필요한 CPU는 vCPU 0.15 정도입니다. 메일 발송은 대부분 SES 응답을 기다리는 시간입니다. |
| Celery beat | Fargate task | 0.25 vCPU, 0.5GB, 1개 | 스케줄이 두 번 실행되지 않도록 하나만 둡니다. 배포할 때도 새 task를 먼저 시작하지 않습니다(최소 0%, 최대 100%). |
| DB | RDS for PostgreSQL 18 | db.t4g.micro, Multi-AZ | 목표 부하에 필요한 CPU는 vCPU 0.1 정도입니다. 연결은 40개 이하로 기본 `max_connections`보다 적습니다. 하나뿐인 저장소라 Multi-AZ로 둡니다. |
| 캐시·브로커 | ElastiCache for Valkey, cluster mode 끔 | cache.t4g.micro, 노드 1개 | 노드를 잃어도 캐시는 다시 채워지고, 잃은 메일 작업은 재발송 스캔이 다시 큐에 넣습니다. 브로커가 DB 1을 사용하므로 cluster mode를 끕니다. |
| 파일 | S3 | 버킷 1개, 객체 읽기만 공개 | CloudFront 없이 버킷 주소를 사용합니다([파일 저장소](0010-file-storage.md)). |
| 메일 | SES SMTP(587, STARTTLS) | 도메인 identity, DKIM, DMARC | 수신자 주소 거부를 smtplib 예외로 구분합니다([메일 발송과 복구](0027-mail-delivery.md)). |
| TLS | ALB + ACM | ALB 1개 | ALB가 TLS를 종료하고 Nginx(80)로 전달합니다. 고정 세션으로 한 사용자가 한 task를 계속 사용합니다. |
| 비밀값 | Secrets Manager | | task 정의의 `secrets`로 환경변수에 넣습니다. 앱은 환경변수로 읽습니다. `SENTRY_DSN`은 일반 환경변수로 넣습니다. |
| 도메인 | Route 53 | 호스팅 영역 1개 | ALB alias, ACM 검증, SES DKIM·DMARC 레코드를 둡니다. |
| 네트워크 | VPC, AZ 2곳 | NAT gateway 1개, S3 gateway endpoint | public 서브넷에는 ALB와 NAT만 둡니다. NAT가 있는 AZ가 멈추면 메일과 Sheets 내보내기가 외부로 나가지 못합니다. 메일은 재시도와 재발송 스캔으로 나중에 발송됩니다. |
| 로그 | CloudWatch Logs | | 컨테이너 stdout을 awslogs로 보냅니다. 오류는 Sentry로 확인합니다. |

- 모든 task는 ARM64(Graviton)로 실행합니다. 같은 크기면 x86보다 싸고, Apple Silicon에서 빌드한 이미지를 그대로 사용합니다.
- Nginx와 Gunicorn을 한 task에 둡니다. compose와 같이 Nginx가 정적 파일을 응답하고, 로그인 시도 횟수 제한과 접근 로그의 검색어 마스킹도 그대로 적용합니다. 정적 파일은 task가 시작할 때 init 컨테이너가 `collectstatic`으로 task 볼륨에 생성합니다.
- 마이그레이션은 서비스를 교체하기 전에 release task(`migrate`)를 한 번 실행해 적용합니다. compose의 `release`와 같은 역할입니다.
- Nginx 앞에 ALB가 있으므로, Nginx가 클라이언트 IP를 복원합니다([요청 횟수 제한과 클라이언트 IP](0024-request-limits-and-client-ip.md)).

```mermaid
flowchart LR
  user([사용자])
  subgraph aws[AWS]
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

### SES 발송 한도

- 샌드박스에서는 하루 200통, 초당 1통까지, 확인된 주소로만 보낼 수 있습니다. 모집을 시작한 날 접수 확인 메일만 약 2,000통이고 신청자 주소는 미리 확인할 수 없으므로, 샌드박스로는 운영할 수 없습니다.
- 운영을 시작하기 전에 운영 리전에서 프로덕션 접근을 요청합니다. 요청서에는 메일 종류(신청자가 직접 신청해 받는 접수 확인 메일과 연락일 안내 메일), 하루 최대 발송량(약 4,000통), 반송과 수신 거부 처리 방법을 적습니다.
- 승인된 한도는 계정마다 다릅니다. 받은 한도를 최대 발송 속도(초당 약 5통)와 비교합니다. 한도와 샌드박스 여부는 리전마다 따로 정해집니다.

### 운영 주소

- `SITE_URL`은 `https://<운영 도메인>`입니다.
- 보내는 사람 주소는 `no-reply@<운영 도메인>`입니다([메일 본문](0028-mail-content.md)). 운영 도메인을 SES identity로 확인해야 이 주소로 보낼 수 있습니다.
- production settings의 HSTS는 하위 도메인까지 적용합니다(`includeSubDomains`). 따라서 모든 하위 도메인이 HTTPS만 사용하는 도메인을 운영 도메인으로 씁니다.

## 검토한 대안

- **ECS on EC2**: 같은 크기면 Fargate보다 한 달에 20달러 안팎 쌉니다. 하지만 AMI 패치와 두 단계 확장(task 수와 인스턴스 수)을 직접 관리해야 하고, 작은 인스턴스는 ENI 수 제한으로 task를 몇 개밖에 실행하지 못합니다. 이 규모에서는 운영 부담이 비용 차이보다 큽니다.
- **EC2 한 대에 compose**: 운영 형태를 그대로 옮길 수 있어 가장 간단합니다. 하지만 서버 하나가 멈추면 서비스도 멈추고, 무중단 배포와 OS 패치를 직접 해야 합니다.
- **지금 Terraform 작성**: 구조를 코드로 남길 수 있습니다. 하지만 배포하기 전에는 `validate` 말고 확인할 방법이 없고, 실제 배포 때 바뀔 값이 많습니다.
- **CloudFront로 미디어 제공**: 캐시와 전송 비용에서 유리합니다. 하지만 이미지가 작고 요청이 적은 지금은 배포, 인증서, 캐시 무효화처럼 관리할 것만 늘어납니다.
- **django-ses(SES API와 task 역할)**: 장기 SMTP 자격 증명이 필요 없습니다. 하지만 smtplib 예외로 구분하는 수신자 주소 거부 처리를 SES API 오류에 맞춰 다시 만들어야 합니다.
- **정적 파일을 S3에 두기**: 배포 중 새 task와 옛 task의 해시 파일이 섞이지 않습니다. 하지만 운영 형태 compose와 Nginx의 정적 파일 처리까지 바꿔야 해서, ALB 고정 세션으로 대신합니다.
- **ElastiCache Serverless**: 노드 크기를 정하지 않아도 됩니다. 하지만 DB 0만 사용할 수 있어 DB 1을 쓰는 브로커를 옮겨야 합니다.

## 결과

### 실제로 배포할 때 바꿀 것

- **Redis**: ElastiCache AUTH는 전송 암호화가 필요합니다. 캐시 주소는 `rediss://`로, 브로커 주소는 `rediss://…/1?ssl_cert_reqs=required`로 바꿉니다. Celery는 `rediss` 주소에 `ssl_cert_reqs`가 없으면 시작하지 않습니다.
- **메일**: SES SMTP 자격 증명을 사용하도록 `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`를 환경변수로 받습니다.
- **Nginx**: 같은 task 안의 Gunicorn 주소는 `127.0.0.1:8000`이므로 upstream을 환경마다 다르게 둡니다(공식 이미지의 템플릿 기능). ECS는 설정 파일을 마운트하지 못하므로, 설정을 넣은 Nginx 이미지를 만듭니다.
- **헬스체크**: ALB는 `Host`에 task IP를 넣어 `/healthz`를 호출하므로 `ALLOWED_HOSTS`에 막힙니다. Nginx가 `/healthz` 요청에만 `Host: localhost`를 넣고, ALB 리스너는 운영 도메인 `Host`만 앱으로 전달합니다.
- **정적 파일 볼륨**: Fargate task 볼륨은 root 소유라 `app` 사용자의 `collectstatic`이 실패합니다. Dockerfile에 같은 경로의 `VOLUME`을 둡니다.
- **프로세스 수**: Fargate에서는 할당한 vCPU와 상관없이 CPU가 2개로 보입니다. Celery `--concurrency`와 `WEB_CONCURRENCY`를 직접 지정합니다.
- **비밀값**: RDS가 관리하는 마스터 비밀번호는 7일마다 바뀌지만, 실행 중인 task는 시작할 때 읽은 값을 계속 사용합니다. 그래서 직접 만든 비밀번호를 Secrets Manager에 둡니다. 값이 없는 시크릿을 참조하면 task가 시작하지 않으므로, Google 키는 빈 JSON(`{}`)으로 먼저 만든 뒤 실제 값을 넣습니다.
- **버킷 공개**: S3 Block Public Access에서 버킷 정책 항목 두 개를 꺼야 공개 읽기 정책을 적용할 수 있습니다.
- **배포 순서**: release task의 종료 코드를 확인한 뒤 서비스를 교체합니다. 옛 task가 잠시 새 스키마로 실행되므로, 마이그레이션은 이전 버전과 호환되게 만듭니다.
- **OpenTelemetry**: `OTEL_EXPORTER_OTLP_ENDPOINT`가 없으면 계측이 꺼집니다. 운영에서 메트릭과 트레이스를 보낼 곳은 정하지 않았습니다.

### 다시 검토할 조건

- 실제 트래픽이 가정(신청 초당 5건, 조회 초당 100요청)의 4배를 넘거나, web task의 CPU 사용률이 계속 60%를 넘으면 task 크기와 개수를 다시 정합니다.
- RDS 연결 수가 `max_connections`에 가까워지면 [실행 환경](0008-runtime-environment.md)의 DB 연결 수 계산으로 다시 확인합니다.
- 운영 규모가 커져 비용이 가장 중요한 기준이 되면 ECS on EC2를 다시 검토합니다.
