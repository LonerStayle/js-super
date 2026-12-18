"""Trusted Codex SessionStart hook. No writes or project-relative imports."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
bootstrap = root / "skills/using-superpowers/SKILL.md"
context = f"""js-super (Codex). 설치 루트는 {root} 이다.
아래 using-superpowers의 도구 이름은 Claude Code 기준이다. js-super 사용 시
{bootstrap.parent / 'references/codex-tools.md'} 를 읽고 Codex 대응 규칙을 적용한다.
일반 기능 개발 요청은 구현 전에 js-super:brainstorm을 사용한다. 버그는 systematic-debugging,
작성된 계획의 실행은 js-super:execute-plan으로 시작한다. 명시 전용 명령은 자동 선택하지 않는다.
시스템과 개발자 지침, 도구 권한 및 사용자가 정한 범위를 지킨다.

{bootstrap.read_text(encoding="utf-8")}"""
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart", "additionalContext": context,
}}))
