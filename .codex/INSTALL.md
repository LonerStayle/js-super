# Codex에 js-super 설치하기

Git과 Python 3.10 이상, `codex plugin` 명령이 있는 Codex CLI를 준비합니다.
macOS와 Linux의 Bash 또는 Zsh 기준입니다. 설치할 때 프로젝트에 Python 패키지를 추가할 필요는 없습니다.

## GitHub에서 설치

터미널에서 한 번 실행합니다.

```bash
codex plugin marketplace add LonerStayle/js-super
codex plugin add js-super@js-super
```

첫 줄의 `LonerStayle/js-super`는 GitHub 주소 `https://github.com/LonerStayle/js-super.git`의 줄임말입니다.
기본 브랜치 `main`을 따라가려면 위 명령을 그대로 사용합니다. 특정 릴리스만 설치하려면 첫 줄을
`codex plugin marketplace add https://github.com/LonerStayle/js-super.git --ref v4.5.0`처럼 태그를 지정한 명령으로 바꿉니다.

## 로컬 사본에서 설치

위 GitHub 방식과 둘 중 하나만 선택합니다. 아직 배포 전인 변경을 시험할 때는
`.agents/plugins/marketplace.json`이 있는 **깨끗한 로컬 사본**을 사용합니다.
저장소 루트 전체가 설치 대상이므로 비밀 파일, 별도 워크트리, 가상환경이 있는 개발 폴더는 피하세요.

```bash
codex plugin marketplace add /absolute/path/to/js-super
codex plugin add js-super@js-super
```

## 첫 실행

1. 작업할 프로젝트에서 새 Codex 세션을 엽니다. 병렬 실행이 필요하면 `codex --subagents`를 사용합니다.
2. `/skills` 또는 `$`로 `js-super:brainstorm`과 `js-super:execute-plan`을 찾습니다.
3. 브레인스토밍은 `$js-super:brainstorm`을 직접 실행합니다. `/hooks`에서 **js-super@js-super → SessionStart**의 [실행 파일](../adapters/codex/session_start.py)을 신뢰해도 일반 대화에서 자동으로 시작하지 않습니다. 명령은 훅 신뢰 여부와 관계없이 사용할 수 있습니다.
4. 파일을 만들지 않고 시작 방법만 추천받으려면 아래 문장을 **Codex 대화창**에 입력합니다.

```text
$js-super:brain-guide 할 일 목록에 반복 일정을 추가하고 싶어요
```

이전 설치 안내로 `~/.agents/skills/superpowers`를 연결했다면 원본 Superpowers가 함께 보일 수 있습니다.
링크 대상과 사용 여부를 확인하세요. js-super 설치에 원본이나 별도 심볼릭 링크는 필요하지 않습니다.

업데이트, 제거, 동작 차이는 [Codex 사용 가이드](../docs/README.codex.md)에 정리했습니다.
