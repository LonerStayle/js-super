"""Run the installed helpers from an unrelated checkout without site-packages."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def project(tmp_path):
    plugin = tmp_path / "플러그인 설치"
    cwd = tmp_path / "다른 저장소"
    shutil.copytree(ROOT / "scripts", plugin / "scripts",
                    ignore=shutil.ignore_patterns("tests", "__pycache__", "personal"))
    (cwd / "scripts").mkdir(parents=True)
    (cwd / "scripts/__init__.py").write_text("raise RuntimeError('project scripts imported')")
    return plugin, cwd


def run(project, tool, *args, status=0):
    plugin, cwd = project
    result = subprocess.run(
        [sys.executable, "-IS", str(plugin / "scripts" / tool), *args],
        cwd=cwd, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == status, (result.stdout, result.stderr)
    return result.stdout


def test_preflight_from_project(project):
    _, cwd = project
    name = "내 계획-implementation-plan.md"
    assert "plan not found" in run(project, "preflight.py", "execute-plan", name, status=1)
    (cwd / name).write_text("---\ncommit_policy: none\n---\n**수정 후**\n")
    assert "commit_policy=none" in run(project, "preflight.py", "execute-plan", name)
    assert "per-task" in run(project, "preflight.py", "subagent", name, status=1)
    assert "ok=True" in run(project, "preflight.py", "code-pretty", name)
    (cwd / name).write_text("---\ncommit_policy: per-task\n---\n")
    assert "ok=True" in run(project, "preflight.py", "subagent", name)
    run(project, "preflight.py", "execute-plan", ".", status=2)


def test_guard_reads_source_from_project(project):
    _, cwd = project
    (cwd / "a.py").write_text("x = 1\n")
    plan = cwd / "demo-implementation-plan.md"
    plan.write_text("### Task 1: Edit\n- Modify: `a.py`\n")
    assert "G1" in run(project, "plan_guard.py", plan.name, status=1)
    plan.write_text(plan.read_text() + """
**원본** (`a.py:1`):
```python
x = 1
```
**수정 후**:
```python
x = 2
```
""")
    run(project, "plan_guard.py", plan.name)
    (cwd / "a.py").write_text("x = 3\n")
    assert "G6" in run(project, "plan_guard.py", plan.name, status=1)
    run(project, "plan_guard.py", "not-found.md", status=2)


def test_skill_scan_namespaces(project):
    _, cwd = project
    roots = [cwd, cwd / "current", cwd / "other"]
    for parent in roots:
        for folder in (".agents", ".claude"):
            path = parent / folder / "skills" / folder[1:]
            path.mkdir(parents=True)
            (path / ".js-super-skill.json").write_text("{}")
    for flags, slug in [([], "claude"), (["--platform", "codex"], "agents")]:
        info = json.loads(run(project, "skill_scan.py", "--home", str(cwd),
                              "--cwd", str(roots[1]), *flags))
        for group in (info["current_project"], info["global"], *info["other_projects"]):
            assert [s["slug"] for s in group["skills"]] == [slug]
        assert len(info["other_projects"]) == 1


def test_buffer_without_pyyaml(project):
    plugin, cwd = project
    subprocess.run([sys.executable, "-IS", "-c", """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from scripts.changelog_buffer import write_manifest, consolidate_to_entry
dest = Path('.js-super/changelog-buffer/한글')
write_manifest(dest / 'task-01.md', {'task_id': 1, 'files_changed': [
    {'path': '가.py', 'line_range': '1-2', 'summary': '변경 ---\\n줄바꿈'}]})
assert '가.py' in consolidate_to_entry(dest, 'CH-01', '2026')
""", str(plugin)], cwd=cwd, check=True)
    assert (cwd / ".js-super/changelog-buffer/한글/task-01.md").is_file()


def test_project_root_tests_are_found_without_collecting_whole_checkout(tmp_path):
    from scripts.code_gate import detect_pytest_paths

    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_unit.py").touch()
    for filename in ("test_hello.py", "hello_test.py", "hello.py", "--bad_test.py"):
        (tmp_path / filename).touch()
    (tmp_path / "test_link.py").symlink_to(tmp_path / "hello.py")
    assert detect_pytest_paths(tmp_path) == ["hello_test.py", "test_hello.py", "tests"]
    (tmp_path / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
    assert detect_pytest_paths(tmp_path) == ["tests"]


def test_auto_flow_from_project(project):
    plugin, cwd = project
    assert run(project, "auto_flow.py", "latest", status=1) == ""
    (cwd / "docs/features/2026-12-18-시작").mkdir(parents=True)
    assert run(project, "auto_flow.py", "latest").strip() == "시작"
    assert subprocess.check_output(
        [sys.executable, "-IS", plugin / "scripts/auto_flow.py", "interrupt"],
        input="잠깐만", text=True, cwd=cwd,
    ).strip() == "stop"
