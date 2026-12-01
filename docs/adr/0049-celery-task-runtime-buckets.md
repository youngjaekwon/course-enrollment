# 0049. Celery 작업 실행 시간 히스토그램: Celery를 직접 계측하고 초 단위 구간 경계를 씀

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- Celery 계측은 작업 실행 시간을 초 단위 히스토그램(`flower.task.runtime.seconds`)으로 남깁니다. 구간 경계는 정하지 않아 OTel 기본값(0, 5, 10, 25 …)을 씁니다. 이 기본값은 밀리초 지표에 맞춘 값입니다(#117).
- 그래서 5초 안에 끝나는 작업은 모두 0~5초 구간에 들어가고, p95가 실제 시간과 상관없이 4.75초로 계산됩니다.
- 구간 경계는 MeterProvider를 만들 때 View로만 정할 수 있습니다. 자동 계측(`initialize()`, [ADR 0025](0025-observability-pipeline.md))은 View 없이 MeterProvider를 만들어 전역으로 등록하고, View를 넘길 방법이 없습니다. upstream Celery 계측도 구간 경계 advisory를 주지 않습니다.

## 결정

- Celery를 자동 계측에서 빼고(`OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=django,celery`) 직접 계측합니다. [ADR 0035](0035-redact-search-in-logs-and-traces.md)에서 Django를 직접 계측하는 방식과 같습니다.
- Celery 계측에는 이 히스토그램에 구간 경계 View를 붙인 MeterProvider를 따로 넘깁니다. 이 MeterProvider는 자동 계측과 같은 환경변수로 resource와 OTLP 내보내기를 정합니다. span은 지금처럼 전역 TracerProvider로 보냅니다.
- 구간 경계는 OTel 의미 규약이 초 단위 HTTP 시간에 권장하는 값(0.005~10초)에, 수 초가 걸리는 시트 내보내기를 위해 30초와 60초를 더한 값입니다.
- 계측 객체(`CeleryInstrumentor`)의 생성자에 타입이 없어서, mypy 설정에 `untyped_calls_exclude = ["opentelemetry.instrumentation.celery"]`를 둡니다.

## 검토한 대안

- **자동 계측보다 먼저 View가 있는 전역 MeterProvider를 등록**: MeterProvider가 하나로 끝나지만, 자동 계측이 다시 등록하려다 실패하며 프로세스마다 경고 로그를 남깁니다. 자동 계측이 만든 MeterProvider도 쓰이지 않은 채 남습니다.
- **선언형 설정(`OTEL_CONFIG_FILE`)**: 파일에 View를 적을 수 있지만, 아직 실험 단계인 별도 패키지가 필요합니다. 파일이 SDK 설정의 유일한 출처가 되어 compose의 `OTEL_*` 환경변수도 모두 파일로 옮겨야 합니다.
- **지수 히스토그램(`OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION`)**: 구간이 값에 맞춰 늘어나지만, 모든 히스토그램이 Prometheus native histogram으로 바뀝니다. 요청 시간 대시보드의 `_bucket` 쿼리를 모두 다시 써야 합니다.
- **entry point로 configurator 등록**: 자동 계측의 공식 확장 방법이지만, 이 프로젝트를 패키지로 설치해야 하고 configurator도 View를 받지 않습니다.

## 결과

- 작업별 p95가 실제 실행 시간 규모로 계산됩니다. 60초를 넘는 작업은 마지막 구간에 모입니다.
- web과 worker 프로세스마다 메트릭을 내보내는 스레드가 하나 더 생깁니다.
- Celery 계측을 직접 켜므로, OpenTelemetry 자동 계측 설정으로 Celery 계측 옵션을 바꿀 수 없습니다.
- upstream Celery 계측이 구간 경계 advisory를 주게 되면 자동 계측으로 되돌릴 수 있습니다.
