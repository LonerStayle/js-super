# Codex에서 js-super 사용하기

[설치 안내](../.codex/INSTALL.md)대로 플러그인을 설치하고 작업할 저장소에서 새 세션을 엽니다.
Codex CLI 0.179.0에서 설치와 명령 등록을 확인했습니다. 아래 예시는 대화창에 한 줄씩 입력합니다.
터미널에서 `codex exec`에 전달할 때는 셸이 `$`를 해석하지 않도록 작은따옴표로 감쌉니다.

## 첫 기능 만들기

| 원하는 작업 | 대화창 입력 |
|---|---|
| 시작 방법만 추천받기 | `$js-super:brain-guide 로그인에 이메일 인증을 넣고 싶어요` |
| 요구사항 정리 | `$js-super:brainstorm 이메일 인증` |
| 기술 설계 | `$js-super:design-tech` |
| 구현 계획 | `$js-super:write-plan` |
| 실행 모드 선택 후 구현 | `$js-super:execute-plan` |
| 마지막 커밋 이후 변경 검사 | `$js-super:check-code --base HEAD` |

단계별 진행에서는 앞 단계가 끝난 후 다음 명령을 입력합니다. 요구사항과 설계를 한 번에 검토하려면
첫 두 문서 작성 단계를 `$js-super:brainstorm-design 이메일 인증`으로 합칠 수 있습니다.
산출물은 대상 저장소의 `docs/features/`에 쌓입니다.

[전체 명령 목록](../README.md#슬래시-명령-목록)의 `/이름`을 `$js-super:이름`으로 바꾸면 됩니다.
37개 명령의 인자와 옵션은 공통입니다. 예를 들어 `$js-super:execute-plan`으로 들어가야
뮤테이션 도구 확인과 실행 방식 선택을 순서대로 거칩니다. 내부 스킬인 `executing-plans`는 인라인 실행 담당입니다.

## 자동 실행과 승인

- 브레인스토밍은 `$js-super:brainstorm`으로 시작합니다. 일반 개발 요청에는 자동으로 실행되지 않습니다. 직접 실행한 `$js-super:epic-handoff`가 다음 파트의 브레인스토밍을 시작하는 동작은 유지됩니다.
- [시작 훅](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)은 CLI에서 `/hooks`, 데스크톱에서 Settings → Hooks로 검토합니다. 명령을 직접 실행할 때는 훅을 신뢰할 필요가 없습니다.
- 선택 도구가 없는 세션에서는 대화로 묻고 답을 기다립니다. `--no-ask`도 질문을 채팅으로 바꿉니다. 설치, 커밋, 삭제 권한은 사용자 선택과 현재 환경 설정을 따릅니다.
- `$js-super:auto-brainstorm` 등 자동 흐름은 직접 지정한 경우에만 시작합니다. 중간 문서 승인을 자동으로 넘기고 구현까지 이어질 수 있습니다.
- 병렬 구현, `slice`, 독립 검증에는 보조 에이전트가 필요합니다. 세션에서 보조 에이전트가 허용되어야 합니다. 계획서의 sonnet·opus 힌트는 문서 호환을 위해 유지하고 실제 Codex 작업자는 세션 모델을 상속합니다.
- 독립 검증자는 부모 대화를 받지 않습니다. 격리를 지원하지 않으면 독립 검증을 완료했다고 표시하지 않습니다. 사용자가 직접 `$js-super:design-tech --no-clean-verify`처럼 요청하면 메인 자체 검증만 수행합니다.

## 환경에 따라 달라지는 동작

| 기능 | Codex에서의 동작 |
|---|---|
| 개인 스킬 | `new-skill`은 선택한 프로젝트 또는 홈의 `.agents/skills/`와 `.claude/skills/`에 함께 만듭니다. `list-skills`, `remove-skill`은 Codex의 `.agents/skills/`만 다룹니다. 기본 제거는 `.agents/removed-skills/`로 옮깁니다. |
| 워크트리 | Git 부모 기록과 환경 파일 복사를 유지합니다. Claude 메모리 링크는 만들지 않습니다. |
| 에픽 인수인계 | 별도 세션에 메시지를 보낼 수 없으면 인수인계 없이 시작할지 묻습니다. |
| 아침 브리핑 | 프로젝트에서 접근 가능한 자료만 보고합니다. Claude 개인 세션 기록을 읽지 않습니다. |
| Claude 문서 관리 | `andrej-init`, `update-claude-md`는 명령 이름과 기존 계약에 따라 CLAUDE.md를 대상으로 합니다. |
| 선택 도구 | [검사 항목별 도구](../README.md#필요한-도구-사용자-환경)가 없으면 건너뛴 항목을 표시합니다. `understand` 계열은 외부 엔진을 별도로 준비합니다. |

## 개인 스킬의 자동 실행 설정

`$js-super:new-skill summarize-pr --project "PR 설명을 한국어로 요약해 줘. 직접 호출만."`을 실행하면 Claude Code의 `/summarize-pr`과 Codex의 `$summarize-pr`로 사용할 수 있습니다. Codex에서는 새 세션을 여세요.

“직접 호출만”, `disable-model-invocation: true`, `allow_implicit_invocation: false` 중 하나만 지정하면 두 도구 모두 자동 실행을 끕니다. 자동 선택을 허용하면 반대 값이 적용됩니다. `--dry-run`으로 두 설정을 미리 볼 수 있습니다. 한쪽에만 기존 파일이 있어도 `--force` 없이는 양쪽 모두 변경하지 않습니다.

## 업데이트와 제거

GitHub로 설치한 경우 터미널에서 마켓플레이스를 갱신한 뒤 다시 설치합니다.
로컬 설치라면 사본을 갱신하고 두 번째 줄부터 실행합니다. 새 세션에서 버전과 훅을 확인합니다.

```bash
codex plugin marketplace upgrade js-super
codex plugin remove js-super@js-super
codex plugin add js-super@js-super
```

완전히 제거하려면 아래 두 줄을 사용합니다. 대상 프로젝트에 작성한 문서는 그대로 남습니다.

```bash
codex plugin remove js-super@js-super
codex plugin marketplace remove js-super
```

## 기여자 검증

`commands/*.md`가 명령 절차의 원본입니다. Codex용 짧은 진입 파일은 명령과 [도구 대응표](../skills/using-superpowers/references/codex-tools.md)를 참조합니다.
[플러그인 설정](../.codex-plugin/plugin.json)은 공통 스킬과 진입 파일을 함께 등록하고 자동 변환을 끕니다.
이 저장소 자체가 마켓플레이스입니다. `scripts/sync-to-codex-plugin.sh`는 원본 Superpowers용입니다.

`commands/*.md`에 `disable-model-invocation: true`가 있으면 [생성기](../adapters/codex/generate.py)가 해당 명령의 `agents/openai.yaml`에 `allow_implicit_invocation: false`를 씁니다.
명령이 위임하는 내부 스킬도 따로 등록되므로, `brainstorming`처럼 자동 선택을 막아야 하는 스킬은 생성기의 `INTERNAL`에도 넣습니다.

개발 의존성을 설치한 뒤 아래 명령으로 생성물을 동기화하고 검사합니다.

```bash
.venv/bin/python adapters/codex/generate.py
.venv/bin/python adapters/codex/generate.py --check
.venv/bin/python -m pytest -q tests/codex scripts/tests/test_plugin_runtime.py
```

명령을 삭제하거나 명시 호출 정책을 바꾸면 생성기가 남은 파일을 알려줍니다. 목록을 확인하고 불필요해진 파일만 정리합니다.
설치 테스트는 임시 HOME과 CODEX_HOME에서 등록, 훅 조회, 검사 실행, 제거를 확인합니다.
CLI가 없으면 설치 테스트를 건너뜁니다. 모델에 요청을 보내거나 개인 훅 신뢰 설정을 바꾸지 않습니다.
CI와 같은 명시 호출 검사까지 하려면 테스트 명령 앞에 `JS_SUPER_TEST_LOOPBACK=1`을 붙입니다. 로컬 모의 서버가 모델에 전달될 입력에 명령 파일 경로가 포함되는지 확인합니다.

실제 동작은 새 프로젝트에서 따로 확인합니다. 시작 훅을 신뢰한 새 세션에
`Let's make a react todo list`를 입력했을 때 브레인스토밍이 자동으로 시작되지 않는지,
`$js-super:brainstorm React 할 일 목록`을 실행하면 기획 대화가 시작되는지,
`$js-super:execute-plan`에서는 실행 방식 선택을 기다리는지, `commit_policy: none`에서는 HEAD가 보존되는지 확인합니다.
