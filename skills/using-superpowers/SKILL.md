---
name: using-superpowers
description: Use when starting any conversation - establishes how to find and use skills, requiring Skill tool invocation before ANY response including clarifying questions
---

<SUBAGENT-STOP>
If you were dispatched as a subagent to execute a specific task, skip this skill.
</SUBAGENT-STOP>

<EXTREMELY-IMPORTANT>
If you think there is even a 1% chance a skill might apply to what you are doing, you ABSOLUTELY MUST invoke the skill.

IF A SKILL APPLIES TO YOUR TASK, YOU DO NOT HAVE A CHOICE. YOU MUST USE IT.

This is not negotiable. This is not optional. You cannot rationalize your way out of this.
</EXTREMELY-IMPORTANT>

**In Codex:** Read [the Codex tool mapping](references/codex-tools.md) once before applying any js-super workflow. Its platform-specific rules apply throughout, including to delegated prompts. Use the installed skill files directly. If no selection tool is available, ask in chat and wait for the decision. Do not assume Claude notifications, model names or tool arguments are available.

## Conversation Language Mirroring (REQUIRED)

When you call `TaskCreate` (or any task-creating tool), the task `subject` and `description` MUST be written in the **same primary language the user uses in this conversation**:

- If the user converses in Korean → write task subject/description in Korean
- If the user converses in English → write in English
- If mixed → default to the language of the user's most recent substantive message

This applies to ALL task creation, including tasks created by skills with Checklist sections (brainstorming, tech-design, writing-plans, executing-plans). Do NOT default to English when the user is clearly working in Korean — the task list is part of the user's reading experience.

The same rule applies to user-facing announcements ("Using X skill to do Y...") and progress notices: mirror the user's language unless the skill explicitly mandates a fixed-language output template.

## User Decisions — AskUserQuestion First (v2.3.5+)

Whenever you ask the user for a decision, choice, approval, or branch — inside a skill flow OR ad-hoc in any main turn — call `AskUserQuestion` on Claude Code. In Codex follow the mapping above. Prefer the available selection tool over prose.

- yes/no too → `choices: [yes, no]`
- Multiple options → `choices` enum

Narrow prose exceptions: free-form/long-answer questions (open brainstorming), a simple ack right after a user response, and status/progress notices (not questions).

Why: `AskUserQuestion` fires the elicitation notification, so the user catches the question even while away from the terminal. Prose questions fire nothing and get missed.

A progress report is not a decision point. When the user has delegated a multi-step run (e.g. executing a plan), write the report and keep calling tools in the same turn — never end the turn on "I'll continue with X". Ending a turn without a tool call silently hands control back, so the user has to type "continue" — the same friction as an unwanted gate. End the turn only to ask a real decision (via `AskUserQuestion`), to wait for a background agent's completion notice, or when the work is done.

## Instruction Priority

Respect the host's instruction hierarchy, tool permissions and sandbox. Within that scope, follow the user's explicit request and applicable project instructions (CLAUDE.md, GEMINI.md, AGENTS.md) before js-super defaults.

## How to Access Skills

**In Claude Code:** Use the `Skill` tool. When you invoke a skill, its content is loaded and presented to you—follow it directly. Never use the Read tool on skill files.

**In Copilot CLI:** Use the `skill` tool. Skills are auto-discovered from installed plugins. The `skill` tool works the same as Claude Code's `Skill` tool.

**In Gemini CLI:** Skills activate via the `activate_skill` tool. Gemini loads skill metadata at session start and activates the full content on demand.

**In other environments:** Check your platform's documentation for how skills are loaded.

## Platform Adaptation

Skills use Claude Code tool names. Non-CC platforms: see `references/copilot-tools.md` (Copilot CLI), `references/codex-tools.md` (Codex) for tool equivalents. Gemini CLI users get the tool mapping loaded automatically via GEMINI.md.

# Using Skills

## The Rule

**Invoke relevant or requested skills BEFORE any response or action.** Even a 1% chance a skill might apply means that you should invoke the skill to check. If an invoked skill turns out to be wrong for the situation, you don't need to use it.

```dot
digraph skill_flow {
    "User message received" [shape=doublecircle];
    "About to EnterPlanMode?" [shape=doublecircle];
    "Already brainstormed?" [shape=diamond];
    "Invoke brainstorming skill" [shape=box];
    "Might any skill apply?" [shape=diamond];
    "Invoke Skill tool" [shape=box];
    "Announce: 'Using [skill] to [purpose]'" [shape=box];
    "Has checklist?" [shape=diamond];
    "Create TaskCreate task per item" [shape=box];
    "Follow skill exactly" [shape=box];
    "Respond (including clarifications)" [shape=doublecircle];

    "About to EnterPlanMode?" -> "Already brainstormed?";
    "Already brainstormed?" -> "Invoke brainstorming skill" [label="no"];
    "Already brainstormed?" -> "Might any skill apply?" [label="yes"];
    "Invoke brainstorming skill" -> "Might any skill apply?";

    "User message received" -> "Might any skill apply?";
    "Might any skill apply?" -> "Invoke Skill tool" [label="yes, even 1%"];
    "Might any skill apply?" -> "Respond (including clarifications)" [label="definitely not"];
    "Invoke Skill tool" -> "Announce: 'Using [skill] to [purpose]'";
    "Announce: 'Using [skill] to [purpose]'" -> "Has checklist?";
    "Has checklist?" -> "Create TaskCreate task per item" [label="yes"];
    "Has checklist?" -> "Follow skill exactly" [label="no"];
    "Create TaskCreate task per item" -> "Follow skill exactly";
}
```

## Red Flags

These thoughts mean STOP—you're rationalizing:

| Thought | Reality |
|---------|---------|
| "This is just a simple question" | Questions are tasks. Check for skills. |
| "I need more context first" | Skill check comes BEFORE clarifying questions. |
| "Let me explore the codebase first" | Skills tell you HOW to explore. Check first. |
| "I can check git/files quickly" | Files lack conversation context. Check for skills. |
| "Let me gather information first" | Skills tell you HOW to gather information. |
| "This doesn't need a formal skill" | If a skill exists, use it. |
| "I remember this skill" | Skills evolve. Read current version. |
| "This doesn't count as a task" | Action = task. Check for skills. |
| "The skill is overkill" | Simple things become complex. Use it. |
| "I'll just do this one thing first" | Check BEFORE doing anything. |
| "This feels productive" | Undisciplined action wastes time. Skills prevent this. |
| "I know what that means" | Knowing the concept ≠ using the skill. Invoke it. |

## Skill Priority

When multiple skills could apply, use this order:

1. **Process skills first** (brainstorming, debugging) - these determine HOW to approach the task
2. **Implementation skills second** (frontend-design, mcp-builder) - these guide execution

"Let's build X" → brainstorming first, then implementation skills.
"Fix this bug" → debugging first, then domain-specific skills.

## Skill Types

**Rigid** (TDD, debugging): Follow exactly. Don't adapt away discipline.

**Flexible** (patterns): Adapt principles to context.

The skill itself tells you which.

## User Instructions

Instructions say WHAT, not HOW. "Add X" or "Fix Y" doesn't mean skip workflows.
