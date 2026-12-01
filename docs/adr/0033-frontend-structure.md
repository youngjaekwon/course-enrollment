# 0033. 화면 구현 구조: 클래스와 include 컴포넌트, 토큰 CSS, manifest로 만든 import map

- 상태: 승인, `fetch`의 403 안내는 대체됨 ([0040](0040-manage-access-401-and-page-permissions.md))
- 날짜: 2026-12-01

## 맥락

- 화면은 Django 템플릿으로 렌더링하고, 일부만 바뀌는 동작은 `fetch`로 DRF API를 부릅니다. 빌드 도구는 쓰지 않습니다([ADR 0002](0002-ssr-templates-with-drf-api.md)). 화면의 모양은 DESIGN.md와 #21 캔버스에 있습니다.
- 화면 이슈 여섯 개(#22, #33, #23, #71, #24, #75)를 여러 세션이 동시에 작업합니다. 템플릿·CSS·JS를 어디에 어떻게 둘지 정하지 않으면 세션마다 기본 템플릿, 공용 컴포넌트, `fetch` 처리를 따로 만듭니다.
- 캔버스 26개 아트보드를 보면 머리글, 버튼, 입력칸, 칩, 토스트, 페이지 이동, 모바일 시트, 표가 두 화면 이상에 나옵니다.
- 운영에서 정적 파일에 오래 캐시를 걸려면 파일 이름에 내용 해시가 붙어야 합니다. 해시를 붙이면 JS 모듈 안의 `import` 경로도 해시가 붙은 이름을 가리켜야 합니다.
- 개발 스택은 nginx가 `/static/`을 시작할 때 모은 파일로 서빙해서, CSS·JS를 고쳐도 다시 모으기 전까지 바뀌지 않았습니다.

## 결정

- **컴포넌트:** 요소 하나로 끝나는 컴포넌트(버튼, 태그, 칩, 입력칸, 카드)는 BEM 클래스만 씁니다. 여러 요소로 이루어졌거나 접근성 연결(`label for`, `aria-describedby`)이나 분기가 있는 컴포넌트(필드, 아이콘, 썸네일, 페이지 이동, 토스트)는 `{% include "components/<이름>.html" with ... only %}`로 씁니다.
- **공용 범위:** 두 화면 이상에서 쓰는 컴포넌트만 공용으로 만듭니다. 한 화면에서만 쓰는 것은 그 화면 이슈에서 그 앱 안에 만듭니다.
- **파일 위치:** 공용(기본 레이아웃, 컴포넌트, 오류 페이지, 공용 CSS·JS, 아이콘)은 `src/templates/`와 `src/static/`에 둡니다. 페이지는 각 앱의 `templates/<앱>/`와 `static/<앱>/`에 둡니다.
- **CSS:** DESIGN.md 토큰은 `tokens.css`의 CSS 변수로 옮기고, 폭 그룹(768px, 1024px)마다 변수 값만 바꿉니다. 컴포넌트 CSS는 파일 하나에 하나씩 둡니다. 상태는 클래스 대신 `aria-*` 속성과 `:disabled`로 스타일해서, JS가 속성만 바꾸면 모양이 따라오게 합니다.
- **JS:** ES 모듈(`type="module"`)로 씁니다. 공용 모듈은 `src/static/js/`에 두고, 페이지마다 진입점 하나를 둡니다. 모듈끼리는 상대 경로로 import합니다.
- **`fetch` 공통 처리:** `request()` 하나가 다음을 맡습니다.
  - CSRF 헤더를 붙이고, 같은 `key`로 다시 보내면 이전 요청을 취소합니다.
  - 403, 네트워크 오류, 그 밖의 서버 오류는 오류 토스트까지 띄웁니다. 관리 화면의 403에는 다시 로그인하는 링크를 붙입니다.
  - 400(필드 오류)과 429(`Retry-After`)는 화면마다 보여 주는 방식이 달라서, 오류 종류만 알려 주고 화면에 맡깁니다.
- **같은 마크업:** 서버와 JS가 같은 마크업을 그리면, partial 템플릿을 페이지 안 `<template>`에 한 번 더 렌더링하고 JS가 복제해 `data-slot`을 채웁니다.
- **정적 파일 캐시:** 운영은 Django 기본 `ManifestStaticFilesStorage`로 파일 이름에 해시를 붙이고, nginx는 해시가 붙은 파일에 1년 `immutable` 캐시를 겁니다. `{% importmap %}` 태그가 manifest에서 `js/` 아래 모듈을 읽어 `"/static/js/api.js": "/static/js/api.<해시>.js"` 형태의 import map을 만듭니다. 브라우저는 상대 import를 절대 경로로 바꾼 뒤 import map에서 찾으므로, JS 파일의 import는 고치지 않습니다.
- **web 컨테이너의 manifest:** `ManifestStaticFilesStorage`는 렌더링할 때 `staticfiles.json`을 읽으므로, 운영 `web` 서비스에 `static` 볼륨을 읽기 전용으로 붙입니다.
- **개발 정적 파일:** 개발 settings는 `STATIC_URL`을 `dev-static/`로 둡니다. nginx의 `/static/` 규칙에 걸리지 않고 runserver가 원본 파일을 바로 서빙합니다.
- **화면 검증:** 서버 렌더링 결과는 Django 테스트로 확인합니다. JS 동작은 DEBUG에서만 열리는 컴포넌트 목록 페이지(`/_components/`, `/_components/manage/`)와 PR 캡처로 확인합니다.

## 검토한 대안

- **모든 컴포넌트를 include로 쓰기**: 사용법이 하나로 모이지만, 버튼이나 태그처럼 요소 하나인 것까지 인자를 늘어놓게 됩니다. 링크와 버튼, 아이콘 유무 같은 조합마다 분기가 생깁니다.
- **Django의 JS import 다시 쓰기(`support_js_module_import_aggregation`)**: 설정 한 줄로 JS 파일 안의 import 경로를 해시 이름으로 바꿉니다. 하지만 JS를 해석하지 않고 정규식으로 찾습니다.
  - 직접 돌려 보니 세미콜론 없는 import나 문자열 안의 import 문이 있으면 `collectstatic`이 실패했습니다.
  - 주석 안의 import 문 문제(Django #34322)는 고치지 않고 문서 경고로 닫혔고, 6.x 문서에도 실험 기능으로 남아 있습니다.
- **import map을 손으로 적기**: 표준 기능이지만 모듈을 추가할 때 목록에 넣는 것을 잊으면, 해시 없는 이름이 1년 캐시로 남아 배포 뒤에도 옛 파일이 쓰입니다. 실패가 드러나지 않습니다.
- **`django-manifeststaticfiles-enhanced`**: JS lexer로 import를 찾지만, 0.x 버전 서드파티 의존성이 늘어납니다.
- **번들러나 빌드 도구**: ADR 0002에서 쓰지 않기로 했습니다.
- **개발에서 수정할 때마다 `collectstatic`**: 설정은 그대로지만, 화면 세션마다 수정이 반영되지 않는 문제를 겪습니다.

## 결과

- 화면 세션은 레이아웃을 상속하고, 컴포넌트 목록 페이지의 마크업을 복사해 화면을 조립합니다. 사용법은 [docs/frontend.md](../frontend.md)에 있습니다.
- 공용 JS 모듈을 `js/` 밖에 두거나 페이지 JS를 여러 파일로 나누면 import map에 들어가지 않습니다. 그럴 때는 `{% importmap %}`이 읽는 경로를 넓힙니다.
- `collectstatic`이 실패하면 web이 뜨지 않습니다. CSS의 `url()`이 없는 파일을 가리키는 경우 같은 실패는 운영 storage로 `collectstatic`을 돌리는 테스트에서 먼저 잡습니다.
- import map은 Baseline 2023 기능입니다. 지원하지 않는 브라우저에서는 페이지 JS가 공용 모듈을 해시 없는 이름으로 받습니다. 같은 내용이라 동작은 같지만 캐시가 갱신되지 않을 수 있습니다.
