# 0043. 화면 코드 린트와 포맷: JS·CSS는 Biome, 템플릿은 djLint

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- 템플릿(`.html`), CSS, JS에는 린터도 포맷터도 없었습니다. 화면 세션 여러 개가 나란히 파일을 만들면서 들여쓰기와 줄바꿈이 세션마다 달랐고, JS의 오타나 쓰이지 않는 코드는 브라우저에서 실행해야 드러났습니다.
- 빌드 도구와 `package.json`은 두지 않습니다([ADR 0002](0002-ssr-templates-with-drf-api.md), [ADR 0033](0033-frontend-structure.md)). 검사는 pre-commit에서 돌고 `make check`와 CI가 같은 검사를 돌립니다([ADR 0010](0010-static-checks-and-ci.md)).
- Django 템플릿은 태그 안 속성 자리에도 `{% if %}`, `{% include %}`가 들어갑니다. 인라인 요소 사이의 공백은 화면에 보이므로, 포맷터가 공백을 넣거나 빼면 화면이 바뀔 수 있습니다.

## 결정

- **JS·CSS:** Biome으로 린트하고 포맷합니다. pre-commit의 `biomejs/pre-commit` 훅에 `additional_dependencies`로 버전을 고정하고, `.js`와 `.css`에만 돌립니다. 설정은 `biome.json`에 둡니다.
  - 규칙은 Biome 기본(recommended)입니다.
  - 포맷은 공백 2칸 들여쓰기, 한 줄 120칸입니다. 120칸은 djLint의 기본 줄 길이와 같습니다. Biome은 한글 한 글자를 2칸으로 셉니다.
- **템플릿:** djLint의 `django` profile로 포맷하고 린트합니다(`djlint-reformat-django`, `djlint-django` 훅). 설정은 `pyproject.toml`의 `[tool.djlint]`에 둡니다.
- **끈 규칙:** 기본 규칙이 이 레포의 결정과 부딪히는 경우만 끕니다.

  | 규칙 | 범위 | 이유 |
  |---|---|---|
  | djLint `H021` 인라인 `style` | `src/notifications/templates/` | HTML 메일은 인라인 `style`로 씁니다([ADR 0034](0034-mail-content.md)) |
  | djLint `H030` meta description | 전체 | description은 페이지마다 `meta` 블록에 둡니다. 레이아웃, 오류 페이지, 메일에는 두지 않습니다 |
  | Biome `noImportantStyles` | `src/static/css/base.css` | `[hidden]`과 모션 줄이기는 컴포넌트 규칙보다 우선해야 합니다. 상태는 속성으로 나타냅니다([docs/frontend.md](../frontend.md)) |

- **공백:** djLint에는 인라인 요소 사이 공백을 지키는 옵션이 없습니다. 글자 옆에 붙여 include하는 partial은 렌더링 결과 앞뒤에 공백이 생기지 않도록 `{% spaceless %}`로 감쌉니다(`components/icon.html`).
- **화면 테스트:** 렌더링된 HTML은 원문 문자열이 아니라 `assertInHTML`로 비교합니다. 속성 몇 개만 확인할 때는 속성 사이 공백을 `\s+`로 허용하는 정규식을 씁니다.

## 검토한 대안

- **Biome HTML 포맷터(실험 단계)**: 템플릿 34개 중 12개를 Django 태그 때문에 읽지 못했습니다. 읽은 템플릿에서도 `{% block %}` 태그를 깨뜨려 공개 화면 전체가 `TemplateSyntaxError`로 렌더링되지 않았습니다.
- **djade, djhtml, djangofmt**: djade는 템플릿 태그 문법만, djhtml은 줄 앞 들여쓰기만 바꿔서 화면 공백을 건드리지 않습니다. 하지만 사용자가 적습니다. PyPI 최근 한 달 다운로드는 djLint 약 449만, djhtml 약 34만, djade 약 7.8만, djangofmt 약 3.8만입니다.
- **ESLint, Prettier, Stylelint**: 많이 쓰지만 도구와 설정 파일이 셋으로 늘어나고, npm 패키지를 따로 고정해야 합니다. Prettier는 Django 템플릿을 망가뜨립니다.
- **템플릿 포맷 없이 린트만**: 화면 세션마다 형식이 달라지는 문제가 남습니다.

## 결과

- 포맷이 틀린 파일이나 린트 오류가 있는 파일은 커밋할 때 막힙니다. 훅이 파일을 고친 경우에는 고친 파일을 다시 스테이징해 커밋합니다.
- pre-commit이 Biome을 설치할 때 Node를 씁니다. 시스템에 Node가 없으면 pre-commit이 내려받습니다.
- djLint는 한 번 실행으로 결과가 안정되지 않는 파일이 있습니다. 훅이 실패하면 다시 실행합니다.
- 앞에 인라인 내용이 있는 태그는 속성이 그 위치에 맞춰 깊게 들여쓰기됩니다. `if` 가지가 한 줄에 몰린 partial은 가지마다 줄을 나눕니다. 이때 그 partial이 쓰이는 자리가 flex 컨테이너처럼 공백이 화면에 보이지 않는 곳인지 확인합니다.
- djLint가 인라인 자리에 공백을 넣을 수 있으므로, 템플릿을 고치면 글자와 아이콘 사이 간격을 화면에서 확인합니다.
