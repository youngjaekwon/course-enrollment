# 화면 구현 규칙

화면(템플릿, CSS, JS)을 만들 때 따르는 규칙입니다. 결정의 배경은 [ADR 0031](adr/0031-frontend-structure.md)에 있고, 모양은 [DESIGN.md](../DESIGN.md)와 디자인 캔버스를 따릅니다.

새 화면은 이 문서와 컴포넌트 목록 페이지를 보고 조립합니다. 컴포넌트 목록은 이 문서에 따로 적지 않습니다.

- 공개 화면 컴포넌트: `/_components/` (`src/templates/catalog/public.html`)
- 관리 화면 컴포넌트: `/_components/manage/` (`src/templates/catalog/manage.html`)
- 두 페이지는 DEBUG에서만 열립니다. 개발 스택의 포트는 worktree마다 다릅니다([ADR 0003](adr/0003-parallel-worktrees.md)).

## 파일 위치

| 무엇 | 어디 |
|---|---|
| 기본 템플릿, 레이아웃 | `src/templates/base.html`, `src/templates/layouts/` |
| 공용 컴포넌트 템플릿 | `src/templates/components/<이름>.html` |
| 오류 페이지 | `src/templates/404.html`, `403.html`, `500.html`, CSS·JS는 `src/static/errors/` |
| 토큰, 기본, 공용 컴포넌트 CSS | `src/static/css/tokens.css`, `base.css`, `components/<이름>.css`, `layouts/<이름>.css` |
| 공용 JS 모듈 | `src/static/js/<이름>.js` |
| 아이콘 | `src/static/icons.svg` |
| 페이지 템플릿 | `src/<앱>/templates/<앱>/<페이지>.html` |
| 페이지 CSS·JS | `src/<앱>/static/<앱>/<페이지>.css`, `<페이지>.js` |
| 한 화면에서만 쓰는 partial | `src/<앱>/templates/<앱>/_<이름>.html` |

공용 컴포넌트나 DESIGN.md를 바꿔야 하면 다른 화면 세션과 겹칠 수 있으므로 먼저 사용자에게 알립니다.

## 페이지 구성

페이지는 레이아웃 하나를 상속합니다.

| 레이아웃 | 블록 |
|---|---|
| `layouts/public.html` | `title`, `meta`, `styles`, `scripts`, `header_start`(모바일 뒤로 가기), `header_title`(모바일 화면 제목), `search_scope`(검색창 앞 분야 선택), `header_end`(모바일 검색 아이콘 자리), `header_nav`(분야 탭), `content` |
| `layouts/manage.html` | `title`, `styles`, `scripts`, `content` |

```django
{% extends "layouts/public.html" %}
{% load static %}
{% block title %}모집 중인 교육{% endblock %}
{% block styles %}<link rel="stylesheet" href="{% static 'courses/list.css' %}">{% endblock %}
{% block scripts %}<script type="module" src="{% static 'courses/list.js' %}"></script>{% endblock %}
{% block content %}
<h1>모집 중인 교육</h1>
{% endblock %}
```

- 브라우저 탭 제목은 `title` 블록 뒤에 ` | 아카데미`가 붙습니다.
- `header_start`에는 `<a class="icon-button site-header__back" href="..." aria-label="뒤로 가기">`와 `chevron-left` 아이콘을 둡니다. 태블릿 이상에서는 보이지 않습니다.
- `header_title`에 `<h1 class="site-header__title">`을 두면 모바일에서는 로고 대신 화면 제목이 보입니다. 같은 제목을 본문에도 두면 한쪽을 폭에 따라 숨겨서 `<h1>`이 하나만 남게 합니다.
- 관리 레이아웃은 staff에게만 메뉴와 사용자 정보를 보여 주고, 아니면 관리자 로그인 링크를 보여 줍니다. 메뉴에는 권한이 있는 화면만 나오고, 현재 메뉴는 주소로 정합니다.
- 관리 화면 뷰는 `common.views.ManagePageView`를 상속하고 `permission_required`에 그 화면이 쓰는 API의 조회 권한을 적습니다. 로그인하지 않았으면 로그인 화면으로 리다이렉트하고, staff가 아니거나 권한이 없으면 403 페이지를 보여 줍니다.

**페이지 URL**

| 화면 | 주소 |
|---|---|
| 교육 목록 | `/` |
| 교육 소개 | `/courses/<slug>/` |
| 신청 | `/courses/<slug>/apply/` |
| 신청 완료 | `/courses/<slug>/apply/done/` |
| 관리 첫 화면 | `/manage/`. 권한이 있는 첫 관리 화면으로 리다이렉트합니다 |
| 신청 관리 | `/manage/applications/` |
| 내보내기 기록 | `/manage/exports/` |

## 컴포넌트 사용

- 요소 하나로 끝나는 컴포넌트는 클래스만 씁니다.

  ```html
  <a class="button button--primary" href="...">신청하기</a>
  ```

- 여러 요소로 이루어진 컴포넌트는 include로 씁니다. 바깥 컨텍스트가 새지 않도록 항상 `only`를 붙입니다. 받는 인자는 컴포넌트 템플릿과 목록 페이지의 예시에 있습니다.

  ```django
  {% include "components/field.html" with id="email" type="email" label="이메일" required=True help="확인 메일을 이 주소로 보내 드립니다." only %}
  {% include "components/icon.html" with name="search" size=22 only %}
  ```

- 신청자에게 보이는 날짜는 `{% load frontend %}` 뒤 `{{ value|korean_date }}`(`2026년 12월 9일(수)`), `{{ value|korean_datetime }}`(`2026년 12월 1일(화) 14:05`)로 씁니다.
  - 교육의 모집 마감일은 `{{ value|korean_short_date }}`로, 올해면 연도를 뺍니다(`12월 9일(수)`). 교육 기간은 `{{ start|korean_period:end }}`로, 끝나는 날이 시작하는 날과 같은 해면 연도를 뺍니다(`12월 28일(월) ~ 2027년 1월 8일(금)`).
  - D-day는 `{{ course.d_day_label }}`(`D-3`, `D-day`, `모집 마감`)이고, API도 같은 값을 `d_day_label`로 반환합니다.
- 상태는 클래스가 아니라 속성으로 나타냅니다. CSS가 속성을 보고 모양을 바꾸므로, JS는 속성만 바꿉니다.

| 상태 | 속성 |
|---|---|
| 오류 | `aria-invalid="true"` |
| 선택(칩, 버튼 묶음) | `aria-pressed="true"`, `aria-checked="true"` |
| 현재 탭, 메뉴, 페이지 | `aria-current="page"`. 같은 페이지 안의 목차는 `aria-current="true"` |
| 비활성 | `disabled`, 링크는 `aria-disabled="true"` |
| 처리 중 | `aria-busy="true"`와 `disabled` |
| 펼침 | `aria-expanded="true"` |

- 입력칸의 `name`은 API 필드 이름과 같게 둡니다. 400 응답의 필드 오류가 그 입력칸 아래에 붙습니다.
- 처리 중 버튼에는 `button__spinner` 아이콘을 미리 넣어 둡니다. `aria-busy="true"`일 때만 보입니다.
- 모바일 시트는 `<dialog class="sheet">`이고, 여는 버튼에 `data-dialog-open="<dialog id>"`를 붙입니다. 닫기는 `<form method="dialog">` 안의 버튼입니다.
  - 시트는 `showModal()`을 직접 호출하지 않고 `data-dialog-open`으로만 엽니다. 그래야 시트가 열린 동안에도 토스트가 시트 위에 보이고 화면 낭독기가 읽습니다.
- 페이지 이동 컴포넌트는 한 페이지에 하나만 둡니다. 복제용 `<template>`의 id가 겹치기 때문입니다.
- 글자 옆에 붙여 include하는 partial은 `{% spaceless %}`로 감쌉니다. 포맷터(djLint)가 줄을 나눠도 앞뒤에 공백이 렌더링되지 않습니다([ADR 0006](adr/0006-static-checks-and-ci.md)).

## CSS

- 색, 글자, 간격, 반경은 `tokens.css`의 변수(`var(--color-primary)`, `font: var(--text-label)`, `var(--space-4)`)로만 씁니다. hex 값, 임의의 px 값, 인라인 `style`을 쓰지 않습니다.
  - 예외: `500.html`은 다른 템플릿과 정적 파일 없이 표시되어야 하므로 `<style>`과 SVG에 값을 직접 씁니다. 색은 `tokens.css`의 같은 값으로 맞추고, 토큰 값을 바꾸면 이 파일도 함께 고칩니다.
- 모바일 스타일을 기본으로 쓰고, `@media (min-width: 768px)`와 `@media (min-width: 1024px)`에서 넓힙니다. 폭마다 달라지는 값은 대부분 변수가 이미 바꿔 줍니다.
  - 예외: 표를 모바일에서 줄로 쌓는 규칙(`.table-scroll--stacked`)과 그 행의 칸 배치는 `@media (max-width: 767px)`에 둡니다. 모바일을 기본으로 쓰면 태블릿에서 표 모양으로 되돌릴 값이 칸마다 생기기 때문입니다.
- 클래스 이름은 BEM입니다. 페이지 CSS의 블록 이름은 페이지 이름으로 시작합니다(`.course-list`, `.course-list-row`).
- 공용 컴포넌트 CSS를 새로 만들면 `base.html`에 `<link>`를 한 줄 추가합니다. 페이지 CSS는 `styles` 블록에서 불러옵니다.

## JS

- 페이지마다 진입점 모듈 하나를 `scripts` 블록에서 `type="module"`로 불러옵니다. 페이지 JS를 여러 파일로 나누지 않습니다.
- 공용 모듈은 상대 경로로 import합니다. 앱 정적 파일에서 공용 모듈까지는 `../js/`입니다.

  ```js
  import { request } from "../js/api.js";
  ```

- 서버 값은 `data-*` 속성이나 `{{ value|json_script:"id" }}`로 전달합니다. 인라인 스크립트, `onclick` 속성, `alert`·`confirm`·`prompt`는 쓰지 않습니다.

**공용 모듈**

| 모듈 | 내보내는 것 |
|---|---|
| `api.js` | `request(url, {method, body, key, handlesNotFound})`, `ApiError`, `isAborted(error)` |
| `toast.js` | `showToast(message, {kind, action})`, `hideToast()` |
| `form.js` | `showFieldErrors(form, fields)`, `setFieldError(control, message)`, `clearFieldErrors(form)` |
| `query.js` | `readQuery()`, `formToQuery(form)`, `fillForm(form, query)`, `writeQuery(query, {replace})`, `onQueryChange(callback)` |
| `template.js` | `cloneTemplate(id, slots)` |
| `pagination.js` | `renderPagination(nav, {page, pageCount, hrefFor})`, `withPage(query, number)`, `onPageLinkClick(nav, go)` |
| `table.js` | `showEmpty(emptyState, message, retry)`. 표의 빈 화면(`.table-empty`)에 문구를 쓰고, `retry`가 있으면 다시 불러오기 버튼을 보여 줍니다 |
| `date.js` | `seoulToday()`, `numericDateTime(seoulIsoDateTime)`, `koreanDate(isoDate, {omitCurrentYear})`, `koreanDateTime(seoulIsoDateTime)`. 템플릿의 `korean_date`(`omitCurrentYear`이면 `korean_short_date`), `korean_datetime`과 같은 모양입니다 |
| `dialog.js` | 모든 페이지에서 자동으로 불러옵니다. `data-dialog-open`을 처리합니다 |

**토스트**

| `kind` | 영역 | 닫힘 |
|---|---|---|
| `success`(기본값) | `role="status"` | 4초 뒤. 마우스나 포커스가 있는 동안은 닫히지 않습니다 |
| `progress` | `role="status"` | 다음 토스트가 나오거나 닫기를 누를 때 |
| `error` | `role="alert"` | 닫기를 누를 때 |

링크 하나를 `action: {label, href, newTab}`으로 붙일 수 있습니다. `newTab`이면 링크 끝에 새 창 아이콘이 붙습니다.

## `fetch`와 오류 처리

`request()`는 JSON을 주고받습니다. GET, HEAD, OPTIONS가 아닌 요청에는 CSRF 헤더를 붙이고, 2xx 응답이 아니면 `ApiError`를 던집니다.

| `error.kind` | 응답 | `request()`가 하는 일 | 화면이 할 일 |
|---|---|---|---|
| `invalid` | 400 | 없음 | `showFieldErrors(form, error.fields)`로 입력칸 아래에 서버 문구를 보여 주고, 요약 토스트를 띄웁니다. 맞는 입력칸이 없는 문구(`non_field_errors` 등)는 반환값으로 받아 토스트에 씁니다 |
| `throttled` | 429 | 없음 | 토스트로 알리고 `error.retryAfter`초 동안 버튼을 잠그고 남은 시간을 버튼 아래에 보여 줍니다 |
| `unauthenticated` | 401 | 오류 토스트. 관리 화면은 로그인이 만료됐다고 알리고 다시 로그인 링크를 붙입니다 | 바꿔 둔 화면을 되돌립니다 |
| `forbidden` | 403 | 오류 토스트. 관리 화면은 그 작업을 할 권한이 없다고 알립니다 | 바꿔 둔 화면을 되돌립니다 |
| `network` | 연결 실패 | 오류 토스트 | 바꿔 둔 화면을 되돌립니다 |
| `failed` | 그 밖의 응답 | 오류 토스트. `handlesNotFound: true`면 404에는 토스트를 표시하지 않습니다 | 바꿔 둔 화면을 되돌립니다. 404를 화면이 직접 처리하면 `handlesNotFound: true`로 호출합니다. 범위를 넘은 페이지는 토스트 없이 마지막 페이지로 이동합니다 |

같은 `key`로 새 요청을 보내면 이전 요청은 취소되고 `AbortError`로 끝납니다. 취소된 요청은 무시합니다.

```js
try {
  const page = await request(`/api/courses/?${query}`, { key: "course-list" });
  render(page);
} catch (error) {
  if (isAborted(error)) {
    return;
  }
  restore();
}
```

## 서버와 JS가 함께 쓰는 마크업

마크업은 partial 하나에만 정의합니다. 바뀌는 글자 자리에 `data-slot`을 두고, 페이지에서 그 partial을 `<template>` 안에 한 번 더 렌더링합니다.

```django
{% for course in courses %}{% include "courses/_course_row.html" with course=course only %}{% endfor %}
<template id="course-row">{% include "courses/_course_row.html" only %}</template>
```

```js
const row = cloneTemplate("course-row", { title: course.title, summary: course.summary });
row.querySelector("[data-detail-link]").href = `/courses/${encodeURIComponent(course.slug)}/`;
```

`cloneTemplate`은 `textContent`만 채웁니다. 링크, 이미지 주소, 속성은 복제한 뒤 직접 바꿉니다. `innerHTML`은 쓰지 않습니다.

## 주소 쿼리

- 주소 쿼리 이름은 API 쿼리 이름과 같게 둡니다. 서버는 첫 화면을 같은 쿼리로 렌더링하고, JS는 같은 쿼리를 API에 그대로 붙입니다.
  - 관리 화면 목록은 서버가 조건 입력칸만 채우고, 표는 처음부터 JS가 그립니다([ADR 0034](adr/0034-application-management-screen.md)).
- 조건을 바꾸면 `formToQuery(form)`로 쿼리를 만들어 API를 다시 호출하고, 불러오기에 성공하면 `writeQuery(query)`로 주소를 바꿉니다. 실패하면 주소와 기록을 그대로 둡니다. 검색어처럼 입력할 때마다 바뀌는 값은 입력을 멈춘 뒤 보내고, `{replace: true}`로 기록을 쌓지 않습니다.
- 뒤로 가기는 `onQueryChange()`에서 `fillForm()`으로 조건을 되돌리고 다시 불러옵니다.
- 조건이 바뀌면 `page`를 지웁니다.

## 정적 파일

- 개발 스택은 `/dev-static/`으로 원본 파일을 서빙하므로, 파일을 고친 뒤 새로 고침만 하면 반영됩니다.
- 운영은 `collectstatic`이 파일 이름에 해시를 붙이고, `base.html`의 import map이 `js/` 아래 공용 모듈을 해시 이름으로 연결합니다. 템플릿에서는 항상 `{% static %}`으로 경로를 씁니다.
- CSS의 `url()`은 실제 있는 파일을 가리켜야 합니다. 없는 파일을 가리키면 `collectstatic`이 실패합니다.

## 동작 확인

- 서버가 렌더링한 결과(보이는 글자, `aria-*` 속성, 링크)는 Django 테스트로 확인합니다.
- JS 동작은 브라우저에서 확인하고, 모바일(390px), 태블릿(820px), 데스크톱(1280px) 화면 캡처를 PR에 남깁니다. 320px에서 가로 스크롤이 생기지 않는지도 봅니다.
