---
description: 명시 호출 전용. 대화로 새 기능의 요구사항을 정리해 <slug>-requirements.md에 작성합니다. 승인 후 /design-tech으로 넘어갑니다.
disable-model-invocation: true
---

# /brainstorm

명령을 인용하거나 사용법을 묻는 경우에는 질문에만 답합니다. 사용자가 직접 실행하면 기능 이름과 옵션을 그대로 넘깁니다. 이름이 없으면 대화에서 묻습니다.

- Claude Code에서는 `/js-super:brainstorm`을 실행하면 Skill 도구로 `js-super:brainstorming`을 호출합니다.
- Codex에서는 `$js-super:brainstorm` 진입점이 가리키는 설치 폴더의 [브레인스토밍 절차](../skills/brainstorming/SKILL.md)를 읽고 따릅니다.

산출물은 `docs/features/<오늘날짜>-<slug>/<slug>-requirements.md` 입니다.

다음 단계는 `/design-tech` 입니다.

## `--no-ask` 플래그 (v2.5+)

`AskUserQuestion` 도구가 느리거나 불안정할 때, 도구 호출을 완전히 우회하고 싶을 때 사용:

`/brainstorm <slug> --no-ask`

질문은 그대로 받지만 메인 에이전트가 채팅 메시지 (prose) 형식으로 묻습니다. 사용자도 채팅으로 응답하면 됩니다. 알람 fire X — 백그라운드 작업 중이면 응답 시점을 직접 체크해야 합니다.

플래그 위치 자유 (`<slug> --no-ask` 또는 `--no-ask <slug>` 모두 가능).
