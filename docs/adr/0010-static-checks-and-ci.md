# 0010. 정적 검사와 CI

- 상태: 승인
- 날짜: 2026-11-29

## 맥락

문서에 쓴 규칙은 어겨도 아무것도 실패하지 않습니다. 지켜야 하는 규칙은 가능하면 도구가 실패로 알려 주어야 하고, 로컬과 CI가 같은 검사를 돌려야 합니다.

## 결정

**정적 검사** (`make check` 하나로 실행, 설정은 `pyproject.toml`)

| 검사 | 도구 |
|---|---|
| 린트·포맷 | ruff `select = ["ALL"]` |
| 타입 | mypy strict + django-stubs |
| 의존 방향 | import-linter |
| 비밀 유출, 파일 위생 | pre-commit (gitleaks, pre-commit-hooks) |
| 동작 | pytest + 커버리지 90% |
| Django | `makemigrations --check`, `check --deploy` |

- ruff에서 끄는 규칙은 세 종류입니다: 포매터와 충돌하는 규칙(ruff 공식 권고), docstring 규칙 `D`(docstring 금지), 저작권 주석 `CPY001`(주석 금지).
- 인라인 `noqa`·`type: ignore`는 쓰지 않습니다. 예외가 필요하면 `pyproject.toml`에 둡니다.

**실행 지점**

| 지점 | 내용 |
|---|---|
| pre-commit | 커밋할 때 ruff, gitleaks, 파일 위생 검사 |
| pre-push | `make check` |
| CI + 브랜치 보호 | `make check`와 이미지 빌드. 우회할 수 없는 최종 관문 |

**주석 금지**: 주석은 코드와 따로 바뀌어 낡습니다. 코드는 이름만으로 설명되게 쓰고, 주석과 docstring은 달지 않습니다. 라이브러리가 자동 생성한 주석(마이그레이션 헤더, Django가 생성한 docstring 등)은 그대로 둡니다. 결정 배경은 ADR로, 알려진 한계는 GitHub 이슈로 옮깁니다.

## 검토한 대안

- **pyright, ty**: Django 플러그인을 완전히 지원하는 것은 mypy뿐입니다.

## 결과

- `make check`의 테스트는 compose의 PostgreSQL을 띄우므로 Docker가 필요합니다.
