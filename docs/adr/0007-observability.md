# 0007. 관측성: OpenTelemetry와 Grafana 스택

- 상태: 대체됨 ([0025](0025-observability-pipeline.md))
- 날짜: 2026-11-29

## 맥락

메일 발송 실패, 느린 요청, 에러를 추적해야 합니다. web과 Celery worker는 서로 다른 프로세스라서, web만 계측하면 메일 작업의 지표와 로그가 빠집니다. 로컬에서는 Grafana 스택으로 보지만 AWS에 배포하면 다른 백엔드로 보낼 수 있으므로, 앱 코드가 수집 백엔드에 묶이지 않아야 합니다.

## 결정

- 계측은 OpenTelemetry로 합니다. Django, psycopg, Redis, Celery는 자동 계측하고, 신청 건수와 메일 성공·실패 같은 도메인 지표는 직접 추가합니다.
- 앱과 worker는 OTLP로 OTel Collector에 보냅니다. Collector는 메트릭을 Prometheus로, 트레이스를 Tempo로, 로그를 Loki로 넘기고, Grafana에서 모두 봅니다.
- 로그는 django-structlog로 JSON을 남기고, trace_id를 넣어 트레이스와 연결합니다.
- Grafana 데이터소스와 기본 대시보드는 파일로 프로비저닝합니다.
- Sentry는 `SENTRY_DSN`이 있을 때만 켭니다.

## 검토한 대안

- **django-prometheus로 `/metrics` 노출**: web 지표만 잡히고, worker 지표는 따로 노출해야 합니다.
- **로그만 남기기**: 요청이 어디서 느려졌는지 추적할 수 없습니다.
- **관리형 서비스(Datadog 등)만 쓰기**: 로컬에서 재현할 수 없고 비용이 듭니다.

## 결과

- M5에서 compose에 otel-collector, prometheus, tempo, loki, grafana가 추가되어 컨테이너가 많아지고, 로컬 메모리 사용이 늘어납니다.
- Loki로 로그를 보내는 경로(Collector OTLP 로그 vs 컨테이너 stdout 수집)는 M5에서 확정하고, 이 ADR을 대체하는 ADR로 남깁니다.
