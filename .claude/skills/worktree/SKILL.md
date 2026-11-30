---
name: worktree
description: 이슈 번호로 병렬 작업용 git worktree를 만든다. compose 프로젝트 이름과 호스트 포트를 worktree마다 나눈 .env를 함께 만든다.
argument-hint: "[이슈번호]"
disable-model-invocation: true
allowed-tools: Bash(${CLAUDE_SKILL_DIR}/scripts/create.sh *)
---

이슈 $0을 다른 세션에서 동시에 작업할 수 있도록 worktree를 만든다.

## 만들기

1. `gh issue view $0 --json number,title,labels,state`로 이슈를 확인한다. 닫힌 이슈면 멈추고 알린다.
2. 브랜치 이름을 정한다: `<type>/$0-<설명>`
   - type: `bug` 라벨이면 `fix`, `documentation` 라벨만 있으면 `docs`, 실행 환경·도구 작업이면 `chore`, 그 밖은 `feat`
   - 설명: 제목을 영어 2~4단어 kebab-case로 줄인다. 예: `feat/12-confirmation-mail`
3. `${CLAUDE_SKILL_DIR}/scripts/create.sh $0 <브랜치>`를 실행한다.
4. 스크립트가 출력한 경로, 브랜치, 포트, 새 세션 시작 명령을 그대로 전한다.

스크립트가 하는 일:

- `origin/main`에서 새 브랜치로 `<레포 디렉터리>-<이슈번호>` 경로에 worktree를 만든다.
- 원래 디렉터리의 `.env`를 복사하면서 `COMPOSE_PROJECT_NAME`을 `<compose 이름>-<이슈번호>`로, 호스트 포트를 `20000 + 이슈번호 × 10`부터 차례로(HTTP, Postgres, Redis, S3, Mailpit, Grafana) 바꾼다. 같은 키를 덧붙이지 않고 그 자리에서 바꾼다.
- `uv sync --locked`로 의존성을 설치한다. git 훅은 원래 디렉터리와 함께 쓴다.

`.env` 내용을 읽거나 출력하지 않는다.

## 정리

PR이 머지된 뒤 사용자가 요청하면, 무엇을 지우는지 알리고 확인을 받은 뒤 실행한다.

```bash
cd <worktree 경로> && docker compose down -v
cd <원래 레포 디렉터리> && git worktree remove <worktree 경로>
git branch -D <브랜치>
```

- `docker compose down -v`는 그 worktree의 compose 프로젝트(개발 스택, DB, 볼륨)만 지운다.
- squash merge한 브랜치는 `git branch -d`로 지워지지 않으므로 `-D`를 쓴다.
