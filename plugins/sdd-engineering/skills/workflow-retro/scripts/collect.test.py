#!/usr/bin/env python3
"""Self-check for collect.py on a synthetic projects dir. Run: python3 collect.test.py"""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect  # noqa: E402

CWD = "/repo"


def ts(sec):
    return f"2026-10-01T10:{sec // 60:02d}:{sec % 60:02d}.000Z"


def usage(i=10, cr=100, cc=50, o=5):
    return {"input_tokens": i, "cache_read_input_tokens": cr, "cache_creation_input_tokens": cc, "output_tokens": o}


def asst(sec, mid, blocks, u=None, model="claude-sonnet-5", side=False):
    return {"type": "assistant", "timestamp": ts(sec), "cwd": CWD, "isSidechain": side,
            "message": {"id": mid, "model": model, "role": "assistant", "content": blocks, "usage": u or usage()}}


def tool(tid, name, inp):
    return {"type": "tool_use", "id": tid, "name": name, "input": inp}


def result(sec, tid, text="ok", err=False, side=False):
    return {"type": "user", "timestamp": ts(sec), "cwd": CWD, "isSidechain": side,
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": text, "is_error": err}]}}


def human(sec, text, side=False):
    return {"type": "user", "timestamp": ts(sec), "cwd": CWD, "isSidechain": side, "message": {"role": "user", "content": text}}


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for l in lines:
            f.write(json.dumps(l) + "\n")


def meta(path, **kw):
    with open(path, "w") as f:
        json.dump(kw, f)


def test_default_pattern():
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = os.path.join(t, "My Project.v2")
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        old = os.getcwd()
        os.chdir(repo)
        try:
            assert collect.default_pattern() == "*My-Project-v2*", collect.default_pattern()
        finally:
            os.chdir(old)


def test_default_pattern_from_a_worktree():
    # A worktree's top level carries the worktree's name; the pattern must still use the main repository's name,
    # or the run-plan session (stored under the main checkout's project directory) is never found.
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = os.path.join(t, "demo-app")
        wt = os.path.join(t, "demo-app-wt", "spec-09-feature")
        os.makedirs(repo)
        git = lambda *a, cwd=repo: subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=t", *a],
                                                  cwd=cwd, check=True, capture_output=True)
        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "init")
        git("worktree", "add", "-q", wt, "-b", "spec-09")
        old = os.getcwd()
        os.chdir(wt)
        try:
            assert collect.default_pattern() == "*demo-app*", collect.default_pattern()
            assert collect.default_pattern("SPEC-09") == "*demo-app*", collect.default_pattern("SPEC-09")
        finally:
            os.chdir(old)


def test_default_pattern_for_a_session_id():
    # A session id is unique: search every project directory, whatever the working directory is.
    assert collect.default_pattern("e66a0456-4fdc-4784-a135-b21b1bb73609") == "*"
    assert collect.default_pattern("s3") == "*"


def build(root):
    p1 = os.path.join(root, "-repo-demo-app")
    p2 = os.path.join(root, "-repo-demo-app--claude-worktrees-x")
    # S1: spec phase. Main message m1 is split over two lines with the same id (usage counted once).
    write(f"{p1}/s1.jsonl", [
        human(0, "Write SPEC-07 for the thing"),
        asst(1, "m1", [{"type": "text", "text": "ok"}]),
        asst(1, "m1", [tool("t1", "Agent", {"subagent_type": "spec-creator", "prompt": "Spec SPEC-07, read docs/a.md"})]),
        result(100, "t1", "done"),
        human(110, "also cover the empty state"),
        human(111, "<task-notification>agent finished</task-notification>"),
    ])
    sub = f"{p1}/s1/subagents"
    write(f"{sub}/agent-a1.jsonl", [
        human(2, "Spec SPEC-07, read docs/a.md", side=True),
        asst(3, "x1", [tool("r1", "Read", {"file_path": "/repo/docs/a.md"}), tool("r2", "Read", {"file_path": "/repo/docs/b.md"})], usage(10, 1000, 0, 5), side=True),
        result(4, "r1", side=True), result(4, "r2", side=True),
        asst(5, "x2", [tool("r3", "Read", {"file_path": "/repo/docs/b.md"})], usage(10, 2000, 100, 5), side=True),
        result(6, "r3", side=True),
        asst(7, "x3", [tool("b1", "Bash", {"command": "pnpm test"})], side=True),
        result(8, "b1", "Exit code 1\nFAIL", err=True, side=True),
        asst(9, "x4", [tool("b2", "Bash", {"command": "pnpm test"})], side=True),
        result(10, "b2", side=True),
        asst(10, "x7", [tool("b4", "Bash", {"command": "sed -n 1,40p docs/c.md && sed -n 41,80p /repo/docs/c.md | head -5"})], side=True),
        result(10, "b4", side=True),
        asst(11, "x5", [tool("t2", "Agent", {"subagent_type": "researcher", "prompt": "find b"})], side=True),
        result(50, "t2", side=True),
        asst(90, "x6", [{"type": "text", "text": "FINAL REPORT"}], side=True),
    ])
    meta(f"{sub}/agent-a1.meta.json", agentType="spec-creator", description="spec", spawnDepth=1)
    write(f"{sub}/agent-a2.jsonl", [
        human(12, "find b", side=True),
        asst(13, "y1", [tool("r4", "Read", {"file_path": "/repo/docs/b.md"})], model="claude-haiku", side=True),
        result(14, "r4", side=True),
        asst(15, "y2", [tool("b3", "Bash", {"command": "git branch x"})], model="claude-haiku", side=True),
        result(16, "b3", "PreToolUse:Bash hook error: blocked by readonly-bash-guard", err=True, side=True),
        asst(49, "y3", [{"type": "text", "text": "b is in docs"}], model="claude-haiku", side=True),
    ])
    meta(f"{sub}/agent-a2.meta.json", agentType="researcher", description="r", spawnDepth=2, parentAgentId="a1")

    # S2: impl phase in a worktree slug; two implementers (rework) and two serial reviewers.
    write(f"{p2}/s2.jsonl", [
        human(200, "/impl SPEC-07"),
        asst(201, "n1", [tool("c1", "Bash", {"command": 'git commit -m "SDD(SPEC-07): review-1"'})]),
        result(202, "c1"),
    ])
    sub2 = f"{p2}/s2/subagents"
    for aid, typ, start, end in [("b1", "implementer", 210, 300), ("b2", "implementer", 310, 400),
                                 ("b3", "architecture-reviewer", 410, 450), ("b4", "security-reviewer", 460, 500)]:
        write(f"{sub2}/agent-{aid}.jsonl", [human(start, f"go {aid}", side=True),
                                            asst(end, f"{aid}-m", [{"type": "text", "text": "done"}], side=True)])
        meta(f"{sub2}/agent-{aid}.meta.json", agentType=typ, description=aid, spawnDepth=1)
    # b1 hands its report back through SubagentHandback; the short text line after it is not the report.
    # Non-ASCII text in prompt and report must survive into digest.md on any platform encoding.
    write(f"{sub2}/agent-b1.jsonl", [
        human(210, "go b1, budget ≥ 300", side=True),
        asst(290, "b1-h", [tool("h1", "SubagentHandback", {"message": "HANDBACK report ≥ ok"})], side=True),
        asst(300, "b1-m", [{"type": "text", "text": "done"}], side=True),
    ])

    # S4: a technical plan run, TECH-03, matched by its commit marker only.
    write(f"{p2}/s4.jsonl", [
        human(700, "/sdd-engineering:run-plan docs/plans/2026-10-04+foundation.md"),
        asst(701, "t1", [tool("c2", "Bash", {"command": 'git commit -m "SDD(TECH-03): plan"'})]),
        result(702, "c2"),
    ])

    # S3: unrelated session, no subagents dir.
    write(f"{p1}/s3.jsonl", [human(600, 'check docs "$ROOT/specs/SPEC-07-x.md" deny'),
                             asst(601, "z1", [tool("g1", "Agent", {"subagent_type": "general-purpose", "prompt": "diff: specs/SPEC-07-x.md"})])])


def test_session_matching():
    with tempfile.TemporaryDirectory() as root:
        p = os.path.join(root, "-repo-demo-app")
        # a: real run (spec-creator agent) whose agent id a9 is also copied into session c
        write(f"{p}/a.jsonl", [human(0, "/sdd-engineering:run-plan SPEC-05"), asst(1, "a1", [{"type": "text", "text": "x"}])])
        write(f"{p}/a/subagents/agent-a9.jsonl", [human(2, "go", side=True), asst(3, "a9m", [{"type": "text", "text": "r"}], side=True)])
        meta(f"{p}/a/subagents/agent-a9.meta.json", agentType="implementer", description="i", spawnDepth=1)
        # b: foreign, only quotes the id in a human prompt, no SDD agent (#27)
        write(f"{p}/b.jsonl", [human(10, "why does SPEC-05 fail the lint?"), asst(11, "b1", [{"type": "text", "text": "x"}])])
        # c: same agent id a9 again (#27); matched through a commit subject (#36)
        write(f"{p}/c.jsonl", [human(20, "continue"), asst(21, "c1", [tool("g", "Bash", {"command": 'git commit -m "feat(api): SPEC-05 add route"'})])])
        write(f"{p}/c/subagents/agent-a9.jsonl", [human(22, "go", side=True), asst(23, "a9m", [{"type": "text", "text": "r"}], side=True)])
        meta(f"{p}/c/subagents/agent-a9.meta.json", agentType="implementer", description="i", spawnDepth=1)
        # d: matched through its branch name only (#36); SPEC-050 on another branch must not match
        br = human(30, "go on")
        br["gitBranch"] = "feat/spec-05-export"
        other = human(40, "go on")
        other["gitBranch"] = "feat/spec-050-other"
        write(f"{p}/d.jsonl", [br])
        write(f"{p}/e.jsonl", [other])
        # f: task handed over by another session, wrapped so it is not a human prompt; two real prompts follow (#31)
        write(f"{p}/f.jsonl", [human(50, "<handover>Run TECH-02 from the plan</handover>"), human(51, "use the staging db"),
                               human(52, "and skip the e2e")])

        skipped = []
        sel = collect.select_sessions(root, "SPEC-05", "*demo-app*", skipped=skipped)
        assert [s["id"] for s in sel] == ["a", "c", "d"], [s["id"] for s in sel]
        assert [s["id"] for s in skipped] == ["b"], skipped
        assert {s["id"]: s["matched_by"].split(":")[0] for s in sel} == {"a": "prompt", "c": "commit", "d": "branch"}
        assert [s["id"] for s in collect.select_sessions(root, "SPEC-05", "*demo-app*", include_foreign=True)] == ["a", "b", "c", "d"]

        d = collect.build_digest(root, "SPEC-05", "*demo-app*")
        assert [a["id"] for a in d["agents"]] == ["a9"] and d["totals"]["agents"] == 1, d["agents"]
        assert [s["id"] for s in d["skipped_sessions"]] == ["b"]
        assert "matched by" in collect.render_md(d) and "Skipped foreign session b" in collect.render_md(d)

        t2 = collect.build_digest(root, "TECH-02", "*demo-app*")
        (f,) = t2["sessions"]
        assert f["matched_by"].startswith("first message"), f["matched_by"]
        assert [i["text"] for i in f["interventions"]] == ["use the staging db", "and skip the e2e"], f["interventions"]
        assert "TECH-02" in f["handed_over_task"]
        assert t2["totals"]["interventions"] == 2


def test_namespaced_and_command_matching():
    """Real transcripts carry plugin-namespaced agent types and the run id inside <command-args> (TECH-10 retro P4)."""
    with tempfile.TemporaryDirectory() as root:
        p = os.path.join(root, "-repo-demo-app")
        cmd = ("<command-message>sdd-engineering:run-plan</command-message>\n"
               "<command-name>/sdd-engineering:run-plan</command-name>\n<command-args>TECH-10</command-args>")
        # g: the real run: /run-plan TECH-10, namespaced SDD agents (one of them a plan-verifier)
        write(f"{p}/g.jsonl", [human(0, cmd), asst(1, "g1", [tool("ga", "Agent", {
            "subagent_type": "sdd-engineering:implementer", "prompt": "Implement chunk 1 of TECH-10"})])])
        for aid, typ in [("g7", "sdd-engineering:implementer"), ("g8", "sdd-engineering:plan-verifier")]:
            write(f"{p}/g/subagents/agent-{aid}.jsonl", [human(2, "go", side=True),
                                                         asst(3, f"{aid}m", [{"type": "text", "text": "r"}], side=True)])
            meta(f"{p}/g/subagents/agent-{aid}.meta.json", agentType=typ, description=aid, spawnDepth=1)
        # h: a human prompt names the run and a namespaced SDD agent ran: not foreign
        write(f"{p}/h.jsonl", [human(10, "fix the TECH-10 review finding"), asst(11, "h1", [{"type": "text", "text": "x"}])])
        write(f"{p}/h/subagents/agent-h7.jsonl", [human(12, "go", side=True), asst(13, "h7m", [{"type": "text", "text": "r"}], side=True)])
        meta(f"{p}/h/subagents/agent-h7.meta.json", agentType="sdd-engineering:implementer", description="i", spawnDepth=1)
        # i: on a branch named after the run, but its SDD agents work on another run: foreign
        br = human(20, "/sdd-engineering:run-plan TECH-11")
        br["gitBranch"] = "docs/tech-10-cold-start-plan"
        write(f"{p}/i.jsonl", [br, asst(21, "i1", [tool("ia", "Agent", {
            "subagent_type": "sdd-engineering:implementer", "prompt": "Implement chunk 1 of TECH-11"})])])

        skipped = []
        sel = collect.select_sessions(root, "TECH-10", "*demo-app*", skipped=skipped)
        assert [s["id"] for s in sel] == ["g", "h"], [s["id"] for s in sel]
        assert sel[0]["matched_by"].startswith("command:"), sel[0]["matched_by"]
        assert [s["id"] for s in skipped] == ["i"], skipped
        assert [s["id"] for s in collect.select_sessions(root, "TECH-10", "*demo-app*", include_foreign=True)] == ["g", "h", "i"]

        d = collect.build_digest(root, "TECH-10", "*demo-app*")
        assert d["rework"]["plan_verifier_runs"] == 1, d["rework"]
        assert {s["id"]: s["phase"] for s in d["sessions"]}["g"] == "impl"


def test_agent_start_and_active_time():
    """A subagent transcript can open with an attachment line that carries the parent session's start time, and a
    resumed agent sits idle between rounds: the start is the Agent call, the active time skips the waits."""
    with tempfile.TemporaryDirectory() as root:
        p = os.path.join(root, "-repo-demo-app")
        write(f"{p}/a.jsonl", [human(0, "go"), asst(100, "m1", [tool("t1", "Agent", {"subagent_type": "implementer", "prompt": "a"})]),
                               asst(400, "m2", [tool("t2", "Agent", {"subagent_type": "implementer", "prompt": "b"})])])
        stale = {"type": "attachment", "timestamp": ts(0)}
        write(f"{p}/a/subagents/agent-a1.jsonl", [
            stale, human(101, "a", side=True),
            asst(110, "x1", [tool("b1", "Bash", {"command": "go test ./..."})], side=True),
            result(310, "b1", side=True),  # a long command is work, not idle time
            asst(320, "x2", [{"type": "text", "text": "done"}], side=True),
            human(900, "one more fix", side=True),  # SendMessage after 580 s of waiting
            asst(930, "x3", [{"type": "text", "text": "fixed"}], side=True),
        ])
        meta(f"{p}/a/subagents/agent-a1.meta.json", agentType="implementer", toolUseId="t1")
        write(f"{p}/a/subagents/agent-a2.jsonl", [stale, human(401, "b", side=True),
                                                  asst(450, "y1", [{"type": "text", "text": "done"}], side=True)])
        meta(f"{p}/a/subagents/agent-a2.meta.json", agentType="implementer", toolUseId="t2")

        d = collect.build_digest(root, "a", "*demo-app*")
        a1, a2 = d["agents"]
        assert (a1["start"], a2["start"]) == (ts(100), ts(400)), (a1["start"], a2["start"])
        assert (a1["duration_s"], a1["active_s"]) == (830, 249), (a1["duration_s"], a1["active_s"])
        assert d["parallelism"]["per_session"]["a"] == {"agent_wall_s": 298, "agent_sum_s": 298}, d["parallelism"]
        assert "active s" in collect.render_md(d)


def main():
    with tempfile.TemporaryDirectory() as root:
        build(root)

        # session selection
        sel = collect.select_sessions(root, "SPEC-07", "*demo-app*")
        assert [s["id"] for s in sel] == ["s1", "s2"], [s["id"] for s in sel]
        assert [s["id"] for s in collect.select_sessions(root, "s3", "*demo-app*")] == ["s3"]
        tech = collect.select_sessions(root, "TECH-03", "*demo-app*")
        assert [s["id"] for s in tech] == ["s4"], [s["id"] for s in tech]
        assert tech[0]["matched_by"].startswith("commit:"), tech[0]["matched_by"]

        d = collect.build_digest(root, "SPEC-07", "*demo-app*")
        s1, s2 = d["sessions"]

        # main-session usage deduped by message.id (m1 appears twice)
        assert s1["usage"]["input"] == 10 and s1["usage"]["output"] == 5, s1["usage"]
        assert s1["phase"] == "spec" and s2["phase"] == "impl", (s1["phase"], s2["phase"])

        # human interventions: second real prompt counts, task-notification does not
        assert [h["text"] for h in s1["interventions"]] == ["also cover the empty state"], s1["interventions"]

        agents = {a["id"]: a for a in d["agents"]}
        assert len(agents) == 6, list(agents)
        a1, a2 = agents["a1"], agents["a2"]
        assert a2["parent"] == "a1" and a2["depth"] == 2
        assert a1["usage"]["cache_read"] == 1000 + 2000 + 5 * 100  # x1, x2, then x3..x7 at the default 100
        assert a1["peak_context"] == 10 + 2000 + 100
        assert a1["model"] == "claude-sonnet-5" and a2["model"] == "claude-haiku"
        assert a1["tools"]["Read"] == 3 and a1["tools"]["Bash"] == 3
        assert a1["final_report"].startswith("FINAL REPORT")
        assert agents["b1"]["final_report"].startswith("HANDBACK"), agents["b1"]["final_report"]
        assert agents["b2"]["final_report"] == "done", agents["b2"]["final_report"]
        assert a1["duration_s"] == 88

        # errors and retries
        assert a1["errors"] == {"exit-code": 1}, a1["errors"]
        assert a2["errors"] == {"hook-denied": 1}, a2["errors"]
        assert a1["retried_after_failure"] == ["pnpm test"]

        # duplication
        dup = d["duplication"]
        assert dup["cross_agent_reads"]["docs/b.md"] == ["a1", "a2"], dup
        assert dup["repeat_reads"] == {"a1": {"docs/b.md": 2, "docs/c.md": 2}}, dup["repeat_reads"]
        assert dup["prompt_named_reads"] == {"a1": ["docs/a.md"]}, dup["prompt_named_reads"]

        # rework + parallelism
        assert d["rework"]["repeated_types"] == {"s2": {"implementer": 2}}, d["rework"]
        assert d["rework"]["review_rounds"] == 1
        serial = d["parallelism"]["serial_readonly"]
        assert ["b3", "b4"] in serial, serial

        # cache hit ratio for a1
        u = a1["usage"]
        assert abs(a1["cache_hit"] - u["cache_read"] / (u["input"] + u["cache_read"] + u["cache_creation"])) < 1e-9

        sub = [a["usage"] for a in d["agents"]]
        cr = sum(x["cache_read"] for x in sub)
        assert abs(d["totals"]["subagent_cache_hit"] - cr / sum(x["input"] + x["cache_read"] + x["cache_creation"] for x in sub)) < 1e-9

        md = collect.render_md(d)
        assert "spec-creator" in md and "docs/b.md" in md

        # main() writes UTF-8 whatever the platform encoding (cp1252 on Windows crashed on "≥").
        out, argv = os.path.join(root, "out"), sys.argv
        sys.argv = ["collect.py", "SPEC-07", "--root", root, "--glob", "*demo-app*", "--out", out]
        try:
            collect.main()
        finally:
            sys.argv = argv
        with open(os.path.join(out, "digest.md"), encoding="utf-8") as f:
            assert "HANDBACK report ≥ ok" in f.read()

    # missing projects / sessions must not crash
    with tempfile.TemporaryDirectory() as empty:
        assert collect.build_digest(empty, "SPEC-99", "*demo-app*")["sessions"] == []

    test_agent_start_and_active_time()
    test_session_matching()
    test_namespaced_and_command_matching()
    test_default_pattern()
    test_default_pattern_from_a_worktree()
    test_default_pattern_for_a_session_id()
    print("collect.test.py: all passed")


if __name__ == "__main__":
    main()
