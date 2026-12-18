"""Local Codex integration. No model, credentials, user settings or trusted hooks needed."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import threading

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[2]
PLUGIN_ID = "js-super@js-super"
CODEX = shutil.which("codex")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def frontmatter(text):
    return yaml.safe_load(text.split("---", 2)[1])


def assert_explicit_only(folder):
    policy = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
    assert policy["policy"]["allow_implicit_invocation"] is False, folder


def test_manifests_and_generated_entries():
    subprocess.run([sys.executable, ROOT / "adapters/codex/generate.py", "--check"], check=True)
    manifest = read_json(ROOT / ".codex-plugin/plugin.json")
    claude = read_json(ROOT / ".claude-plugin/plugin.json")
    catalog = read_json(ROOT / ".agents/plugins/marketplace.json")
    assert manifest["name"] == catalog["plugins"][0]["name"] == "js-super"
    assert catalog["name"] == "js-super"
    for key in ("name", "version", "repository", "homepage"):
        assert manifest[key] == claude[key]
    names = set()
    for folder in manifest["skills"]:
        for skill in (ROOT / folder).glob("*/SKILL.md"):
            text = skill.read_text(encoding="utf-8")
            meta = frontmatter(text)
            name = meta["name"]
            assert name == skill.parent.name and name not in names
            names.add(name)
            assert 0 < len(meta["description"]) <= 1024
            if folder == "./adapters/codex/skills/":
                links = re.findall(r"\]\(([^)]+)\)", text)
                assert [(skill.parent / link).resolve() for link in links] == [
                    ROOT / "skills/using-superpowers/references/codex-tools.md",
                    ROOT / "commands" / f"{name}.md",
                ]
    assert {"brainstorm", "execute-plan", "slice", "check-code", "epic"} <= names


def test_codex_honors_claude_command_restrictions():
    for command in (ROOT / "commands").glob("*.md"):
        if frontmatter(command.read_text(encoding="utf-8")).get("disable-model-invocation"):
            assert_explicit_only(ROOT / "adapters/codex/skills" / command.stem)


def new_skill_examples():
    # Personal skills are written by the command, outside the plugin generator.
    text = (ROOT / "commands/new-skill.md").read_text(encoding="utf-8")
    section = text.split("### 3-4.", 1)[1].split("### 3-5.", 1)[0]
    return section, re.findall(r"```yaml\n(.*?)\n```", section, re.DOTALL)


def test_new_skill_invocation_examples():
    section, examples = new_skill_examples()
    pairs = re.findall(r"`disable-model-invocation: (true|false)`\s*\|\s*"
                       r"`allow_implicit_invocation: (true|false)`", section)
    assert set(pairs) == {("true", "false"), ("false", "true")}
    claude, codex, policy = map(yaml.safe_load, examples)
    assert claude["disable-model-invocation"] is True
    assert claude["user-invocable"] is True
    assert codex == {"name": claude["name"], "description": claude["description"]}
    assert policy["policy"]["allow_implicit_invocation"] is False


def test_brainstorm_requires_a_command():
    internal = ROOT / "skills/brainstorming"
    skill = frontmatter((internal / "SKILL.md").read_text(encoding="utf-8"))
    # Claude must still be able to delegate from a user-invoked command.
    assert skill["user-invocable"] is False
    assert not skill.get("disable-model-invocation")
    assert_explicit_only(internal)
    for name in ("brainstorm", "epic-handoff"):
        command = (ROOT / f"commands/{name}.md").read_text(encoding="utf-8")
        meta = frontmatter(command)
        assert meta["disable-model-invocation"] is True
        assert meta.get("user-invocable", True) is True
        assert f"/{name}" in skill["description"]
        assert "js-super:brainstorming" in command


@pytest.mark.parametrize("harness", ["claude", "codex"])
def test_startup_does_not_prompt_for_brainstorming(harness, tmp_path):
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path)}
    if harness == "claude":
        env["CLAUDE_PLUGIN_ROOT"] = str(ROOT)
        command = ["bash", ROOT / "hooks/session-start"]
    else:
        command = [sys.executable, "-I", ROOT / "adapters/codex/session_start.py"]
    output = json.loads(subprocess.check_output(command, env=env, cwd=tmp_path))
    context = output["hookSpecificOutput"]["additionalContext"].replace(str(ROOT), "")
    assert (ROOT / "skills/using-superpowers/SKILL.md").read_text().rstrip() in context
    assert "brainstorm" not in context.lower()
    assert "브레인스토밍" not in context


def inventory(cwd, env):
    """Ask the same server as the UI, including explicitly invoked skills."""
    with subprocess.Popen([CODEX, "app-server", "--stdio"], cwd=cwd, env=env,
                          text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def send(method, params, request_id=None):
            message = {"method": method, "params": params}
            if request_id is not None:
                message["id"] = request_id
            print(json.dumps(message), file=proc.stdin, flush=True)
            if request_id is not None:
                for line in proc.stdout:
                    response = json.loads(line)
                    if response.get("id") == request_id:
                        assert "error" not in response, response
                        return response["result"]
                pytest.fail(f"Codex stopped while waiting for {method}")

        timer = threading.Timer(30, proc.kill)
        timer.start()
        try:
            send("initialize", {"clientInfo": {"name": "js-super-test", "version": "1.0"}}, 1)
            send("initialized", {})
            params = {"cwds": [str(cwd)]}
            skills = send("skills/list", {**params, "forceReload": True}, 2)["data"][0]
            hooks = send("hooks/list", params, 3)["data"][0]
            assert not skills["errors"] and not hooks["errors"], (skills["errors"], hooks["errors"])
            return ([s for s in skills["skills"] if s.get("pluginId") == PLUGIN_ID],
                    [h for h in hooks["hooks"] if h.get("pluginId") == PLUGIN_ID])
        finally:
            timer.cancel()
            proc.terminate()


def check_personal_skill_policy(run, home):
    _, (_, codex, policy) = new_skill_examples()
    name = yaml.safe_load(codex)["name"]
    skill = home / ".agents/skills" / name
    (skill / "agents").mkdir(parents=True)
    (skill / "SKILL.md").write_text(f"---\n{codex}\n---\n\nPERSONAL_SKILL_TEST\n")
    config = skill / "agents/openai.yaml"
    for allowed in (False, True, False):
        config.write_text(policy.replace("false", "true") if allowed else policy)
        prompt = run(CODEX, "debug", "prompt-input", "hello")
        assert (f"- {name}:" in prompt) == allowed
    return name


def check_explicit_prompt(run, personal_skill):
    """Inspect the CLI's actual model input with a loopback-only Responses stub."""
    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Response

    requests = []

    def respond(request):
        requests.append(json.dumps(request.json["input"]))
        events = [
            {"type": "response.created", "response": {"id": "r_test"}},
            {"type": "response.output_item.done", "item": {
                "type": "message", "id": "msg_test", "role": "assistant",
                "content": [{"type": "output_text", "text": "OK"}]}},
            {"type": "response.completed", "response": {"id": "r_test"}},
        ]
        stream = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        return Response(stream, content_type="text/event-stream")

    with HTTPServer(host="127.0.0.1") as server:
        server.expect_request("/v1/responses", method="POST").respond_with_handler(respond)
        cases = {f"$js-super:{name}": f"commands/{name}.md"
                 for name in ("brainstorm", "new-skill", "check-code", "execute-plan")}
        cases[f"${personal_skill}"] = "PERSONAL_SKILL_TEST"
        for command, marker in cases.items():
            requests.clear()
            run(CODEX, "exec", "--ephemeral", "--sandbox", "read-only",
                "-c", 'model_provider="fixture"', "-c", 'model_providers.fixture.name="fixture"',
                "-c", 'model_providers.fixture.wire_api="responses"',
                "-c", f'model_providers.fixture.base_url="{server.url_for("/v1")}"',
                f"{command} demo")
            assert requests and marker in requests[0]
            assert "js-super (Codex)." not in requests[0]  # untrusted hook


@pytest.mark.skipif(not CODEX, reason="Install Codex CLI to run the local marketplace test")
def test_codex_install_discover_run_remove(tmp_path):
    home, src, project = (tmp_path / d for d in ("빈 홈", "source", "외부 프로젝트"))
    (home / ".codex").mkdir(parents=True)
    project.mkdir()
    # Never copy the checkout's .git, worktrees, caches or local configuration.
    for folder in (".agents/plugins", ".claude-plugin", ".codex-plugin", "adapters/codex",
                   "agents", "assets", "commands", "hooks", "scripts", "skills"):
        shutil.copytree(ROOT / folder, src / folder, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", ".DS_Store", "personal"))
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(home / ".codex"),
           "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C", "PYTHONUTF8": "1"}

    def run(*args):
        result = subprocess.run(args, cwd=project, env=env, text=True, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=30)
        assert result.returncode == 0, (args, result.stdout, result.stderr)
        return result.stdout

    run("git", "init", "-q", "-b", "main")
    run("git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
        "commit", "--allow-empty", "-qm", "initial")
    run(CODEX, "plugin", "marketplace", "add", str(src))
    installed = json.loads(run(CODEX, "plugin", "add", PLUGIN_ID, "--json"))
    plugin = Path(installed["installedPath"])
    assert plugin.is_relative_to(home)
    assert installed["version"] == read_json(src / ".codex-plugin/plugin.json")["version"]
    skills, hooks = inventory(project, env)
    expected = {f"js-super:{p.stem}": plugin / "adapters/codex/skills" / p.stem / "SKILL.md"
                for p in (src / "commands").glob("*.md")}
    expected.update({f"js-super:{p.parent.name}": plugin / p.relative_to(src)
                     for p in (src / "skills").glob("*/SKILL.md")})
    assert len(skills) == len(expected)
    assert {s["name"]: Path(s["path"]) for s in skills if s["enabled"]} == expected
    prompt = run(CODEX, "debug", "prompt-input", "Let's make a react todo list")
    implicit = set(re.findall(r"js-super:[a-z0-9-]+(?=:)", prompt))
    assert "js-super:execute-plan" in implicit
    assert {"js-super:brainstorm", "js-super:brainstorming",
            "js-super:auto-execute-plan", "js-super:auto-executing-plans",
            "js-super:remove-worktree", "js-super:slice"}.isdisjoint(implicit)
    for name, path in expected.items():
        policy = path.parent / "agents/openai.yaml"
        if policy.exists() and not yaml.safe_load(policy.read_text())["policy"]["allow_implicit_invocation"]:
            assert name not in implicit

    assert [h["eventName"] for h in hooks] == ["sessionStart"]
    assert hooks[0]["trustStatus"] == "untrusted"
    command = shlex.split(hooks[0]["command"])
    assert command == ["python3", "-I", str(plugin / "adapters/codex/session_start.py")]
    output = json.loads(run(*command))["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    assert (plugin / "skills/using-superpowers/SKILL.md").read_text() in output["additionalContext"]
    personal_skill = check_personal_skill_policy(run, home)
    if os.environ.get("JS_SUPER_TEST_LOOPBACK") == "1":
        check_explicit_prompt(run, personal_skill)

    plan = project / "로그인-implementation-plan.md"
    plan.write_text("---\ncommit_policy: none\n---\n")
    env["JS_SUPER_ROOT"] = str(plugin)
    for source, needle, expected_text in [
        ("commands/execute-plan.md", "mutation-tools;", "MUTATION_TOOLS_OK"),
        ("skills/executing-plans/SKILL.md", 'preflight.py" execute-plan', "commit_policy=none"),
        ("skills/executing-plans/SKILL.md", "scripts/code_gate.py", "변경 파일 1개"),
        ("skills/js-super-sub-driven/SKILL.md", "scripts/code_gate.py", "변경 파일 1개"),
        ("commands/slice.md", "scripts/code_gate.py", "변경 파일 1개"),
    ]:
        line, = [s for s in (plugin / source).read_text().splitlines() if needle in s]
        assert expected_text in run("bash", "-c", line.replace("<PLAN_PATH>", plan.name))
    assert run("git", "status", "--porcelain", "-z").strip("\0") == f"?? {plan.name}"
    run(CODEX, "plugin", "remove", PLUGIN_ID)
    assert inventory(project, env) == ([], [])
