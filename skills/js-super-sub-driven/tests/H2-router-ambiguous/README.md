# H2 — Entry Router: 모호한 피처 → AskUserQuestion 게이트

## 시나리오

명시적 small 신호 없는 피처. AI 가 small/large 분명 판정 X → 게이트 발화.

## 입력

```
/js-super:brainstorm 로그 포맷 변경하고 싶어
```

Codex에서는 `$js-super:brainstorm 로그 포맷 변경하고 싶어`를 입력한다.

## 기대 동작

1. js-super:brainstorming Step 0 라우터 발화
2. small 신호 부재 (키워드 X, 단일 파일/함수 명시 X)
3. 가벼운 원본 흐름과 js-super 흐름 중 어느 쪽으로 진행할지 묻는다.
4. 원본 흐름을 고르면 `/og-brainstorm`을 안내하고 기다린다. js-super를 고르면 기획 대화를 진행한다.
5. 새 세션에서 명령 없이 같은 문장만 입력했을 때는 위 질문이 나오지 않는다.

## 매핑

- AC-7 (모호한 피처로 라우터 게이트 발화 확인)
- FR-3 (Step 0 라우터)
