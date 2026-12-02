# 0006. 정적 검사와 CI

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- 문서에 쓴 규칙은 어겨도 아무것도 실패하지 않습니다. 지켜야 하는 규칙은 가능하면 도구가 실패로 알려야 하고, 로컬과 CI가 같은 검사를 실행해야 합니다.
- 화면 코드(템플릿, CSS, JS)는 여러 세션이 동시에 만듭니다. 검사가 없으면 들여쓰기와 줄바꿈이 세션마다 다르고, JS의 오타나 쓰이지 않는 코드는 브라우저에서 실행해야 드러납니다.
- 빌드 도구와 `package.json`은 두지 않습니다([화면과 API 구성](0004-server-rendering-and-api.md)).
- Django 템플릿은 태그의 속성 자리에도 `{% if %}`, `{% include %}`가 들어갑니다. 인라인 요소 사이의 공백은 화면에 보이므로, 포맷터가 공백을 넣거나 빼면 화면이 바뀔 수 있습니다.

## 결정

### 검사 도구

`make check` 하나로 모든 검사를 실행합니다.

| 검사 | 도구 |
|---|---|
| Python 린트·포맷 | ruff `select = ["ALL"]` |
| 타입 | mypy strict, django-stubs |
| 의존 방향 | import-linter |
| 비밀값 유출, 파일 위생 | pre-commit(gitleaks, pre-commit-hooks) |
| JS·CSS 린트·포맷 | Biome |
| 템플릿 린트·포맷 | djLint `django` profile |
| 동작 | pytest, 커버리지 90% |
| Django | `makemigrations --check`, `check --deploy` |

### 실행 지점

| 지점 | 내용 |
|---|---|
| pre-commit | 커밋할 때 ruff, Biome, djLint, gitleaks, 파일 위생 검사 |
| pre-push | `make check` |
| CI와 브랜치 보호 | `make check`와 이미지 빌드. 우회할 수 없는 최종 관문입니다. |

### 주석 금지

- 주석은 코드와 따로 바뀌어 낡습니다. 코드는 이름만으로 설명되게 쓰고, 주석과 docstring을 달지 않습니다.
- 라이브러리가 자동 생성한 주석(마이그레이션 헤더 등)은 그대로 둡니다.
- 결정의 배경은 ADR로, 알려진 한계는 GitHub 이슈로 남깁니다.

### 규칙 예외

- 인라인 `noqa`, `type: ignore`는 쓰지 않습니다. 예외가 필요하면 `pyproject.toml`이나 `biome.json`에 둡니다.
- ruff에서 전체로 끄는 규칙은 세 종류입니다. 포매터와 충돌하는 규칙(ruff 공식 권고), docstring 규칙 `D`(docstring 금지), 저작권 주석 `CPY001`(주석 금지)입니다.
- 화면 검사는 기본 규칙(Biome recommended, djLint `django` profile)을 쓰고, 이 레포의 결정과 부딪히는 규칙만 끕니다.

| 규칙 | 범위 | 이유 |
|---|---|---|
| djLint `H021` 인라인 `style` | 메일 템플릿 | HTML 메일은 인라인 `style`로 씁니다([메일 본문](0028-mail-content.md)). |
| djLint `H030` meta description | 전체 | description은 페이지마다 `meta` 블록에 둡니다. 레이아웃, 오류 페이지, 메일에는 두지 않습니다. |
| Biome `noImportantStyles` | `base.css` | `[hidden]`과 모션 줄이기는 컴포넌트 규칙보다 우선해야 합니다. |

### 화면 코드 형식

- JS와 CSS는 공백 2칸 들여쓰기, 한 줄 120칸입니다. 120칸은 djLint 기본 줄 길이와 같습니다.
- Biome은 pre-commit 훅의 `additional_dependencies`로 버전을 고정합니다.
- djLint에는 인라인 요소 사이 공백을 지키는 옵션이 없습니다. 글자 옆에 붙여 include하는 partial은 `{% spaceless %}`로 감싸, 렌더링 결과 앞뒤에 공백이 생기지 않게 합니다.
- 화면 테스트는 렌더링된 HTML을 원문 문자열이 아니라 `assertInHTML`로 비교합니다. 속성 몇 개만 확인할 때는 속성 사이 공백을 `\s+`로 허용하는 정규식을 씁니다.

## 검토한 대안

- **pyright, ty**: Django 플러그인을 완전히 지원하는 타입 검사기는 mypy뿐입니다.
- **Biome HTML 포맷터(실험 단계)**: 템플릿 34개 중 12개를 Django 태그 때문에 읽지 못했습니다. 읽은 템플릿에서도 `{% block %}` 태그를 깨뜨려 공개 화면 전체가 렌더링되지 않았습니다.
- **djade, djhtml, djangofmt**: 화면 공백을 건드리지 않지만 사용자가 적습니다. PyPI 최근 한 달 다운로드는 djLint 약 449만, djhtml 약 34만, djade 약 7.8만, djangofmt 약 3.8만입니다.
- **ESLint, Prettier, Stylelint**: 많이 쓰지만 도구와 설정 파일이 세 개로 늘고, npm 패키지를 따로 고정해야 합니다. Prettier는 Django 템플릿을 망가뜨립니다.
- **템플릿은 포맷 없이 린트만**: 세션마다 형식이 달라지는 문제가 남습니다.

## 결과

- `make check`의 테스트는 compose의 PostgreSQL을 실행하므로 Docker가 필요합니다.
- 포맷이 틀리거나 린트 오류가 있는 파일은 커밋할 때 막힙니다. 훅이 파일을 고쳤으면 고친 파일을 다시 스테이징해 커밋합니다.
- pre-commit은 Biome을 설치할 때 Node를 씁니다. 시스템에 Node가 없으면 pre-commit이 내려받습니다.
- djLint는 한 번 실행으로 결과가 안정되지 않는 파일이 있습니다. 훅이 실패하면 다시 실행합니다.
- djLint가 인라인 자리에 공백을 넣을 수 있습니다. 템플릿을 고치면 글자와 아이콘 사이 간격을 화면에서 확인합니다. `if` 가지가 한 줄에 몰린 partial을 줄 나눔할 때는 그 partial이 공백이 보이지 않는 자리(flex 컨테이너 등)에 쓰이는지 확인합니다.
