---
description: "명시 호출 전용. 설명을 받아 프로젝트 또는 전체에서 쓸 개인 스킬을 만들고 Claude Code와 Codex의 자동 실행 설정을 맞춥니다."
argument-hint: "[<slug>] [--project|--global] [--force] [--dry-run] <자유 텍스트 설명>"
disable-model-invocation: true
---

# New Skill 빌더 (프로젝트 / 전체 skill 자동 생성)

Claude Code와 Codex 중 어디에서 실행하든 `$ARGUMENTS`를 한 번 해석해 선택한 범위에 **두 도구용 스킬을 함께** 만듭니다. 이름, 설명, 수행 절차와 자동 실행 여부를 일치시킵니다. 도구별 설정은 § 3-4에 따릅니다.

| 대상 | 스킬 폴더 | 폴더 안에 쓸 파일 |
|---|---|---|
| Claude Code | `<ROOT>/.claude/skills/<slug>/` | `SKILL.md`, `.js-super-skill.json` |
| Codex | `<ROOT>/.agents/skills/<slug>/` | `SKILL.md`, `agents/openai.yaml`, `.js-super-skill.json` |

스킬 이름은 64자 이내로 `^[a-z0-9]+(-[a-z0-9]+)*$`를 만족해야 합니다. 두 경로에서 상위 폴더, 파일 또는 백업 경로에 심링크가 있으면 따라 쓰지 않습니다.

## 1. 사전 검증

`$ARGUMENTS` 가 비어있으면 다음 안내 후 중단:

> 어떤 skill 을 만들지 한 줄로 설명해주세요.
>
> 예: `/new-skill "사용자가 .md 파일을 저장하면 prettier 로 자동 포맷하는 skill"`
> 예: `/new-skill summarize-pr --project "PR을 요약해 줘. 명령으로만 실행해 줘."`
> 예: `/new-skill --dry-run "..."` (실제 Write 전 미리보기)
> 예: `/new-skill auto-format --force "..."` (덮어쓰기 허용)

## 2. 입력 파싱

`$ARGUMENTS` 토큰 분해:

- **첫 토큰이 kebab-case (소문자 + 하이픈) 패턴 매치** → slug 인자로 인식
- **`--project` / `--global` 토큰** → 스코프 플래그로 인식 (위치 무관). 둘 다 주면 안내 후 중단
- **`--force` / `--dry-run` 토큰** → 플래그로 인식 (위치 무관)
- 자동 실행에 대한 지시와 설정값은 § 3-4에서 처리합니다. 이 값은 스킬 이름, 설명, 수행 단계에 섞지 않습니다.
- **나머지 (보통 따옴표 묶음)** → 자유 텍스트

예시:
```
/new-skill auto-format-md --project --dry-run "사용자가 .md 파일 저장하면 prettier 로 포맷"
↓
- slug 인자: "auto-format-md"
- 스코프: project
- 플래그: ["--dry-run"]
- 자유 텍스트: "사용자가 .md 파일 저장하면 prettier 로 포맷"
```

`/new-skill --dry-run "..."` 처럼 slug 인자가 없으면 § 3 단계에서 자동 생성. 스코프 플래그가 없으면 § 2.5 단계에서 사용자에게 묻습니다.

## 2.5. 스코프 결정 (프로젝트 / 전체)

두 스킬에 공통으로 적용할 위치를 정합니다. 이 단계에서는 폴더를 만들지 않습니다.

- **`--project` 명시** → `<ROOT>`는 현재 프로젝트 디렉터리입니다.
- **`--global` 명시** → `<ROOT>`는 사용자 홈 디렉터리입니다.
- **둘 다 없음** → **`AskUserQuestion` 도구로 스코프를 묻습니다** (응답 전 진행 X):

  ```json
  {
    "questions": [
      {
        "question": "이 skill 을 어디에 만들까요?",
        "header": "생성 스코프",
        "multiSelect": false,
        "options": [
          {"label": "프로젝트", "description": "현재 프로젝트의 .claude/skills와 .agents/skills에 만듭니다."},
          {"label": "전체(글로벌)", "description": "홈의 ~/.claude/skills와 ~/.agents/skills에 만듭니다."}
        ]
      }
    ]
  }
  ```

  사용자 선택으로 `<ROOT>`를 확정합니다. 모호하면 한 번 더 묻습니다. 선택 도구가 없으면 대화로 묻습니다.
- 확정된 스코프 값(`project` / `global`)은 § 5 의 마커 파일 `scope` 필드에 기록합니다.

## 3. LLM 분해 (5 단계)

### 3-1. 트리거 조건 추출 → `description` 필드 (1줄)

자유 텍스트의 **"~ 했을 때 / ~ 하면 / ~ 시"** 패턴을 catch 해서 `description` 형식으로 변환:

- 권장 패턴: `"Use when ..."` 또는 `"When the user ..."`
- max 120자 (초과 시 자동 trim — § 4 룰 적용)
- 1줄 (개행 절대 X)
- 능동태 동사로 시작 권장

예시:
```
입력: "사용자가 .md 파일을 저장하면 prettier 로 자동 포맷"
↓
description: "Use when the user saves a .md file — auto-format with prettier and report changed lines."
```

### 3-2. 수행 동작 추출 → 본문 instruction (bite-sized step 1~7)

자유 텍스트의 **동사구** 를 catch 해서 bite-sized step 으로 분해. 각 step:

- `### Step N — <헤더>` 형식
- 짧은 설명 1~3줄
- 권장 1~7 step. 8+ 단계는 사용자에게 "분리 필요" alert (강제 차단 X)

step 폭주 catch 시 다음 한 줄을 사용자에게:

> ⚠️ 입력 분해 결과 step {N} 개입니다. 너무 많을 수 있어요. 큰 작업이면 skill 두 개로 분리하는 것을 권합니다. 그대로 진행하려면 같은 명령을 다시 호출해주세요. 분리하려면 자유 텍스트를 두 개로 나눠 두 번 호출해주세요.

### 3-3. 슬러그 자동 생성 (또는 명시 인자 사용)

- 명시 인자 있으면 그대로 사용 (예: `/new-skill auto-format-md "..."` → `auto-format-md`)
- 없으면 자유 텍스트의 핵심 명사구 catch + 영문 kebab-case 변환:
  - 한국어 입력 → 핵심 의미 catch 후 영문화 (예: "마크다운 포맷터" → `markdown-formatter`)
  - 모호 시 prose 1줄 묻고 진행:

    > 슬러그 자동 생성이 모호합니다. 직접 지정해주시거나 다시 호출해주세요. 후보: `<slug-candidate-1>`, `<slug-candidate-2>`.

  - 무한 clarifying 방지 — 1회만 묻고 사용자 응답으로 확정 또는 abort.

### 3-4. 자동 실행 여부와 메뉴 표시

어느 도구에서 요청했든 호출 방식은 한 번만 정합니다. 사용자가 한쪽 설정만 지정해도 아래 표의 같은 행을 적용합니다. 두 값은 서로 반대인 YAML 불리언입니다. 이 명령 자체의 맨 위 설정은 생성할 스킬에 상속하지 않습니다.

| 사용자 요청 | Claude Code의 `SKILL.md` | Codex의 `agents/openai.yaml` 안 `policy` |
|---|---|---|
| 명령으로만, 직접 호출만, 자동 실행 금지 | `disable-model-invocation: true` | `allow_implicit_invocation: false` |
| 자동 선택 허용, 상황에 맞으면 자동 실행 | `disable-model-invocation: false` | `allow_implicit_invocation: true` |

- 신규 스킬은 별도 지시가 없으면 기존처럼 자동 선택을 허용합니다. 명시 호출 전용이면 기능을 설명하는 문장을 쓰고 § 4-2와 § 4-3의 자동 발동 경고는 생략합니다.
- 덮어쓸 때 새 지시가 없으면 기존 설정을 유지합니다. 한쪽에만 값이 있으면 그 값을 기준으로 두 설정을 맞춥니다. 두 값 모두 없으면 기본 동작인 자동 선택 허용을 유지합니다. 사용자가 자동 선택을 다시 허용하면 기존 차단값도 바꿉니다.
- 같은 요청의 두 설정이 충돌하거나 기존 값이 충돌하는데 새 지시가 없으면, 쓰기 전에 `AskUserQuestion`으로 “직접 호출만”과 “자동 선택 허용” 중 하나를 한 번 묻습니다. 응답 전에는 쓰지 않습니다.
- Claude Code의 `user-invocable`은 메뉴 표시와 직접 호출 여부입니다. 새로 만들 때는 `true`, 갱신할 때는 기존 표시 설정이 기본입니다. “숨겨”, “자동만”이면 `false`로 두고, Codex에서 같은 숨김을 보장할 수 없음을 알린 뒤 작성 전에 확인합니다. 기존 설정까지 합쳤을 때 숨김과 직접 호출 전용이 겹치면 Claude에서 호출할 방법이 없습니다. “메뉴에 표시하고 직접 호출만” 또는 “메뉴에서 숨기고 자동 선택 허용” 중 하나를 확인한 뒤 진행합니다.

예를 들어 “PR을 요약해 줘. 직접 호출만”은 다음과 같습니다. 첫 두 블록은 각 `SKILL.md` 맨 위의 `---` 사이에 들어갑니다.

**Claude Code** · `SKILL.md`

```yaml
name: summarize-pr
description: "PR의 변경 내용과 검증 결과를 요약합니다."
user-invocable: true
disable-model-invocation: true
```

**Codex** · `SKILL.md`

```yaml
name: summarize-pr
description: "PR의 변경 내용과 검증 결과를 요약합니다."
```

**Codex** · 같은 스킬 폴더의 `agents/openai.yaml`

```yaml
policy:
  allow_implicit_invocation: false
```

### 3-5. 충돌 검증

선택한 범위 안에서 **두 스킬 폴더를 모두 먼저 확인**합니다. 기존 `SKILL.md`, 출처 표식, Codex의 `agents/openai.yaml` 중 하나라도 있으면 충돌입니다. 기존 설정을 읽어 § 3-4를 적용합니다. 값이 불명확하면 임의로 자동 실행을 켜지 않습니다.

- `--dry-run`은 `--force`나 충돌 여부와 관계없이 § 5-1로 갑니다.
- 한쪽만 충돌해도 `--force`가 없으면 양쪽 모두 쓰지 않고 § 5-2로 갑니다.
- 충돌 시 `--force`가 있으면 § 5-3, 모두 새 파일이면 § 5-4로 갑니다.

**확정한 스코프 위치만 검증한다.** 반대 스코프(`--project` 면 글로벌, `--global` 이면 프로젝트) 또는 js-super 의 `<plugin>/skills/` cache 의 동일 이름 skill 은 검증 X — 사용자 catch 영역 (§ 6 보고 메시지 끝에 안내).

## 4. 사전 검증 룰 (Write 직전)

다음 3 휴리스틱 적용:

### 4-1. description 길이 (max 120자, 1줄)

- 120자 초과 → 자동 trim (마지막 토큰 단위 cut) + 사용자에게 한 줄 알림:

  > ℹ️ description 이 120자를 넘어 자동 정리했습니다. 원본 의도와 다르면 옵션 다시 빼고 호출해주세요.

- 개행 포함 → 자동 단일 줄 변환 (개행 → 공백)

### 4-2. 트리거 명확성 (warn 수준, 강제 X)

- "Use when" / "When the user" 패턴 미매치 시 prose 한 줄 안내:

  > ℹ️ description 이 트리거 패턴 ("Use when ...") 으로 시작하지 않아요. 자동 발동 정확도를 위해 권장합니다. 그래도 진행할게요.

### 4-3. 동사 시작 (warn 수준, 강제 X)

- 능동태 동사로 시작 X (예: "This skill ..." / "A helper ...") 시 prose 한 줄 안내:

  > ℹ️ description 이 동사로 시작하지 않아요. 자동 발동 정확도를 위해 권장합니다. 그래도 진행할게요.

### 4-4. 비밀값 / 토큰 / 하드코딩 경로 catch (abort)

자유 텍스트 또는 분해 결과에 다음 패턴 catch 시 즉시 abort:

- AWS key (`AKIA...`)
- OpenAI/Anthropic key (`sk-...`, `sk-ant-...`)
- Slack token (`xoxb-...`, `xoxp-...`)
- 일반 API key 패턴 (`api_key=` / `Bearer ` / 32+ hex 문자열)
- 사용자 PC 경로 (`/Users/<name>/` / `~/Library/` / `/home/<name>/`)

abort 메시지:

> ⚠️ 자유 텍스트에 비밀값 / 사용자 PC 경로로 보이는 패턴이 있어 중단했습니다.
>
> 해당 부분: `<catch 한 부분>`
>
> skill 본문에 비밀값 / 토큰 / 사용자 환경 경로를 박지 마세요. 환경변수 또는 빌더 호출 시점에 사용자 입력으로 받는 패턴을 권장합니다.

## 5. Write 또는 Dry-run 분기

쓰기 전에 두 경로와 자동 실행 여부를 알립니다. 두 `SKILL.md`의 공통 내용은 한 번만 작성하고, 도구별 호출 표기와 설정만 구분합니다. 개인 스킬에는 플러그인 생성기를 실행하지 않습니다.

### 마커 파일 규약 (출처 표식)

각 `SKILL.md` 옆에 `.js-super-skill.json`을 작성합니다. 두 표식에 같은 스코프와 생성 시각을 기록합니다. `/list-skills`와 `/remove-skill`은 실행한 도구의 폴더에서 이 표식을 확인합니다.

```json
{
  "generated_by": "js-super:new-skill",
  "scope": "<project|global>",
  "created": "<YYYY-MM-DDTHH:MM:SS>"
}
```

### 5-1. `--dry-run` 명시 시 (Write X)

저장할 두 경로, 각 `SKILL.md`의 프론트매터, 공통 본문, Codex의 `agents/openai.yaml`, 두 출처 표식과 충돌 여부를 보여줍니다. 자동 선택 허용 또는 직접 호출 전용인지 함께 표시합니다. 디렉터리, 파일, 백업을 만들거나 수정하지 않습니다.

### 5-2. 기존 파일 존재 + `--force` 없음 (abort)

충돌한 경로를 모두 보여주고 어느 쪽도 변경하지 않았다고 알립니다. 다른 이름을 쓰거나 `--dry-run`으로 미리 보거나 `--force`로 백업 후 덮어쓸 수 있다고 안내합니다.

### 5-3. 기존 파일 존재 + `--force` (백업 + 덮어쓰기)

1. Read 도구로 덮어쓸 모든 파일을 읽습니다. 기존 Codex YAML에서는 `policy.allow_implicit_invocation`만 갱신하고 다른 설정은 보존합니다. 안전하게 읽거나 수정할 수 없으면 양쪽 모두 중단합니다.
2. 기존 파일마다 같은 폴더의 `<파일명>.bak-<YYYYMMDDHHMMSS>`에 원문을 백업합니다. 백업 경로가 이미 있거나 백업에 실패하면 원본은 변경하지 않습니다.
3. 모든 백업이 끝나면 § 5-4로 진행합니다.

### 5-4. 쓰기와 확인

1. 필요한 폴더를 만듭니다. Codex의 `agents/openai.yaml`을 먼저 써서 새 스킬이 설정 없이 노출되는 일을 방지합니다.
2. 각 `SKILL.md`에 `name`과 따옴표로 감싼 한 줄 `description`을 넣습니다. Claude Code에만 `user-invocable`과 `disable-model-invocation`을 추가합니다. 두 본문과 출처 표식을 작성합니다.
3. 다섯 파일을 다시 읽고 이름, 설명, 수행 절차, 출처 표식을 확인합니다. § 3-4에서 결정한 행과 두 자동 실행 설정을 각각 대조하고 Claude의 메뉴 설정까지 일치할 때만 성공으로 보고합니다.
4. 쓰기나 확인이 실패하면 중단합니다. 이번에 쓴 내용이 그대로인 파일만 복구 대상으로 삼습니다. 덮어쓴 원본은 백업에서 복구하고 이번에 새로 만든 파일만 정리합니다. 도중에 바뀐 파일은 건드리지 않습니다. 복구하지 못한 파일은 경로와 백업 위치를 알립니다.

## 6. 보고 양식

### 6-1. 성공

선택한 범위, 두 스킬 경로, 출처 표식과 백업 위치, 자동 선택 허용 여부를 요약합니다. 자동 선택이 켜져 있으면 발동 조건도 알려줍니다.

- Claude Code에서는 `/<slug>`로 호출합니다. `user-invocable: false`면 직접 호출이 숨겨졌다고 알립니다.
- Codex에서는 새 세션에서 `$<slug>`로 확인하도록 안내합니다.
- 반대 범위나 다른 플러그인의 동일 이름은 확인하지 않았습니다. 목록과 정리는 도구별로 별개입니다.

### 6-2. Dry-run — § 5-1 그대로

### 6-3. 충돌 abort — § 5-2 그대로

### 6-4. 비밀값 catch abort — § 4-4 그대로

## 7. 금지

- **description 1줄 이상 (개행 / 120자+ 그대로) 금지** — 자동 trim 룰 (§ 4-1) 우선 적용
- **동일 이름 skill 덮어쓰기 (`--force` 없이) 금지** — § 5-2 abort
- **skill 본문에 비밀값 / 토큰 / 하드코딩 경로 박기 금지** — § 4-4 catch
- **확정 스코프 외 위치 (반대 스코프 / `<plugin>/skills/`) 자동 검증 금지** — D-T4 단순성. 사용자 catch 영역
- **출처 표식(`.js-super-skill.json`) 작성 누락 금지** — 신규/덮어쓰기 Write 시 반드시 함께 작성 (§ 5). 누락 시 `/list-skills` 조회·`/remove-skill` 삭제 대상에서 빠짐
- **`commands/<slug>.md` 자동 생성 금지** — commands 는 hot-reload 미지원이라 빌더 의미 ↓ (META-BUILDER §2). skill 만 생성

## 8. dogfood 시나리오 (사용자 검증용)

각 시나리오는 다른 도구에서 실행해도 같은 설정이 나와야 합니다.

| 시나리오 | 입력 | 기대 |
|---|---|---|
| T-1 이름 자동 결정 | `/new-skill "사용자가 X 하면 Y 와 Z 차례로 수행"` | 범위를 한 번 물은 뒤 두 폴더에 같은 이름으로 생성 |
| T-2 이름 지정 | `/new-skill my-helper --project "..."` | 프로젝트의 두 폴더에 생성, 기본은 자동 선택 허용 |
| T-3 dry-run | `/new-skill --dry-run "..."` | 메인 응답 preview + Write X |
| T-4 충돌 + force X | (T-1 직후 재호출) | abort + 기존 파일 안내 |
| T-5 충돌 + --force | `/new-skill my-helper --force "..."` | 백업 (`.bak-<timestamp>`) + 덮어쓰기 |
| T-6 비밀값 catch | `/new-skill "AWS_KEY=AKIA... 박아"` | abort + 비밀값 catch 안내 |
| T-7 description 길이 위반 | `/new-skill "150자 넘는 길고 모호한 설명..."` | 자동 trim + 사용자 알림 |
| T-8 직접 호출 | Claude Code에서 `/<slug>`, Codex 새 세션에서 `$<slug>` | 두 도구에서 같은 절차 실행 |
| T-9 한쪽만 지정 | `disable-model-invocation: true` 또는 `allow_implicit_invocation: false` 중 하나만 요청 | 두 도구에서 명시 호출 전용 |
| T-10 기존 설정 | 한쪽만 직접 호출 전용으로 지정된 스킬을 `--force`로 갱신 | 별도 지시가 없으면 두 쪽 모두 직접 호출 전용 유지 |
| T-11 다시 허용 | 자동 선택 허용을 지정해 `--force`로 갱신 | 기존 차단 해제, 다른 Codex 설정 보존 |
| T-12 한쪽 충돌 | Codex 정책 파일만 이미 존재 | `--force`가 없으면 양쪽 모두 변경 없음 |

T-1 / T-3 / T-4 / T-8 = critical. T-5 / T-6 / T-7 = edge case.
