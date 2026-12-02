# 0044. 운영 형태의 로컬 TLS: Caddy가 ALB 대신 TLS를 끝내고, 주소는 127.0.0.1

- 상태: 승인, Nginx가 보는 클라이언트 주소는 대체됨 ([0056](0056-aws-deployment-architecture.md))
- 날짜: 2026-12-01

## 맥락

- 운영에서는 ALB가 TLS를 끝내고 `X-Forwarded-Proto`를 넣습니다. Nginx는 그 값을 그대로 넘깁니다([ADR 0004](0004-runtime-environment.md), [ADR 0026](0026-load-testing.md)).
- production settings는 HTTPS 리다이렉트, secure 쿠키, HSTS(1년, 하위 도메인 포함)를 켭니다.
- 로컬의 운영 형태(`compose.yml`)에는 ALB가 없습니다. 그래서 브라우저로 열면 https로 리다이렉트된 뒤 접속이 끊깁니다.
- 헤더만 붙이면 페이지는 열리지만, 브라우저의 `Origin`이 `http://…`라서 POST가 CSRF 검사에서 403이 납니다.
- 부하 테스트는 compose 네트워크 안에서 헤더를 직접 붙여 Nginx를 부르므로 이 문제가 없습니다.
- 프로젝트를 검토하는 사람이 운영 형태를 띄워 그대로 써 볼 수 있어야 합니다.
- 운영 형태 이미지 주소는 S3 포트를 가리킵니다. 페이지만 https로 열면 http인 이미지가 섞인 콘텐츠로 막힙니다.

## 결정

- 운영 형태에서는 Caddy가 ALB 자리에서 TLS를 끝냅니다.
  - Caddy가 `HTTP_PORT`를 https로 받아 Nginx로 넘깁니다. `X-Forwarded-Proto`와 `X-Forwarded-For`는 Caddy가 넣습니다.
  - S3 포트도 Caddy가 https로 받아 S3로 넘깁니다.
  - Nginx와 production settings는 바꾸지 않습니다.
- 인증서는 Caddy 내장 로컬 CA(`local_certs`)로 발급하고, CA는 `caddy-data` 볼륨에 둡니다. 브라우저 경고는 처음 한 번 넘깁니다.
- 운영 형태 주소는 `https://127.0.0.1:<HTTP_PORT>/`입니다.
  - 브라우저는 HSTS를 포트와 상관없이 호스트 단위로 기억합니다. `localhost`로 열면, 그 뒤 같은 기기의 `http://localhost:…` 개발 스택까지 https로 강제될 수 있습니다.
  - IP 주소는 HSTS 대상으로 기억되지 않습니다(RFC 6797).
  - IP 주소에는 SNI가 없으므로 `default_sni`로 인증서를 고릅니다.
- 개발 스택(`compose.override.yml`)은 Caddy를 끄고, 지금처럼 Nginx가 `HTTP_PORT`를 http로 받습니다. 두 형태가 같은 포트 번호를 쓰므로 새 포트를 배정하지 않습니다.

## 검토한 대안

- **mkcert로 신뢰된 인증서**: 경고가 없지만 검토자가 mkcert를 설치하고 시스템 신뢰 저장소에 CA를 넣어야 합니다. 신뢰된 인증서로 `localhost`를 열면 HSTS가 저장되는 문제도 커집니다.
- **Nginx가 직접 TLS를 끝냄**: 운영 Nginx 설정과 달라지고, 인증서를 만들 방법이 따로 필요합니다.
- **로컬에서만 production 설정 완화(`CSRF_TRUSTED_ORIGINS` 등)**: 운영과 다른 설정으로 확인하게 되고, 그 값이 운영 설정에 섞일 수 있습니다.
- **Caddy용 포트를 따로 배정**: 개발 스택과 동시에 띄울 수 있습니다. 하지만 worktree 포트 배정(ADR 0017)과 `.env`에 키가 늘어납니다.

## 결과

- 검토자는 `docker compose -f compose.yml up` 뒤 `https://127.0.0.1:<HTTP_PORT>/`로 운영 형태를 그대로 씁니다. 메일 링크(`SITE_URL`)와 이미지 주소도 이 주소를 씁니다.
- 개발 스택으로 돌아가기 전에 운영 형태를 `docker compose -f compose.yml down`으로 내려야 합니다. 개발 설정에서는 Caddy가 꺼진 서비스라 `make up`과 `make down`이 Caddy를 내리지 않고, Caddy가 포트를 계속 잡습니다.
- Caddy를 지나므로 Nginx가 보는 클라이언트 주소는 Caddy입니다. ALB 뒤에서와 같은 모양입니다.
