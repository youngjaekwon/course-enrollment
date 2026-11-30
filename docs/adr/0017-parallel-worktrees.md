# 0017. 병렬 작업: worktree마다 compose 프로젝트와 포트를 나눔

- 상태: 승인
- 날짜: 2026-11-30

## 맥락

- 여러 Claude Code 세션이 서로 다른 이슈를 동시에 작업하려고 합니다(#39).
- 한 디렉터리에서는 브랜치를 바꿔 가며 한 번에 하나만 작업할 수 있습니다.
- git worktree로 디렉터리를 나눠도 compose 프로젝트 이름(`name: course-enrollment`), 호스트 포트, 테스트 DB가 겹칩니다. 다른 worktree에서 `make up`을 하면 실행 중인 스택이 그 worktree의 코드로 바뀝니다.
- `.env`는 git에 없어서 worktree마다 만들어야 합니다.

## 결정

- 이슈마다 `<레포 디렉터리>-<이슈번호>` 경로에 git worktree를 만들고, 브랜치는 `origin/main`에서 만듭니다.
- worktree의 `.env`는 원래 `.env`를 복사하면서 두 가지를 바꿉니다. 프로젝트 이름이 다르면 볼륨도 따로 생겨서 개발 DB와 테스트 DB가 나뉩니다.
  - `COMPOSE_PROJECT_NAME`: `<compose 이름>-<이슈번호>`
  - 호스트 포트: `20000 + 이슈번호 × 10`부터 HTTP, Postgres, Redis, S3, Mailpit, Grafana 순서
- 같은 키를 끝에 덧붙이지 않고 그 자리에서 바꿉니다. compose는 뒤의 값을, django-environ은 앞의 값을 쓰기 때문입니다.
- 이 과정은 `/worktree <이슈번호>` skill(`.claude/skills/worktree/`)로 하고, 사용자만 실행할 수 있습니다.
- 코드와 compose 파일은 바꾸지 않습니다. `COMPOSE_PROJECT_NAME`이 compose 파일의 `name:`보다 우선합니다.

## 검토한 대안

- **레포를 여러 번 clone**: 완전히 나뉘지만, clone마다 git 훅을 설치해야 하고 브랜치를 주고받으려면 push를 거쳐야 합니다.
- **개발 스택 하나를 함께 씀**: 준비할 것이 없지만, 한 세션의 `make up`이 다른 세션의 스택을 바꾸고 테스트 DB를 함께 씁니다.
- **빈 슬롯 번호로 포트 배정**: 포트 번호가 작지만, 어느 슬롯을 쓰는지 따로 기록해야 합니다. 이슈 번호로 정하면 기록할 것이 없습니다.

## 결과

- worktree마다 개발 스택과 볼륨이 생깁니다. PR이 머지되면 skill에 적힌 순서로 지웁니다.
- 여러 PR이 같은 ADR 번호를 고르거나 `uv.lock`이 충돌할 수 있습니다. ADR 번호는 PR을 만들기 직전에 main을 기준으로 정하고, `uv.lock`은 rebase한 뒤 `uv lock`으로 다시 만듭니다.
- 이슈 번호가 약 2900을 넘으면 포트가 macOS의 임시 포트 범위(49152부터)와 겹칩니다. 그때 계산식을 바꿉니다.
