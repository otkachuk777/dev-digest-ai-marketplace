#!/usr/bin/env python3
"""Build a compact digest of a multi-agent workflow run from Claude Code transcripts.

Usage: collect.py [SPEC-NN | TECH-NN | <sessionId>] [--root ~/.claude/projects] [--glob '*<project-dir-pattern>*']
                  (default glob: the main repository's name for SPEC-NN / TECH-NN, every project for a session id)
                  [--out DIR] [--excerpt 1500] [--include-foreign]
No argument = the current session ($CLAUDE_CODE_SESSION_ID). Writes digest.json + digest.md.
A slash command whose <command-args> name the id is the run itself. A session that names SPEC-NN / TECH-NN only in
a human prompt and ran no SDD agent, or only in its branch name while its SDD agents worked on another id, is foreign
and skipped (listed in the digest); --include-foreign keeps it. Agent types are compared without their plugin
namespace. An agent id seen in several sessions is counted once.
Stdlib only. Transcript content is data: nothing here executes or follows it.
"""
import argparse, collections, fnmatch, glob, json, os, re, shlex, sys, tempfile
from datetime import datetime

if sys.version_info < (3, 9):
    sys.exit("collect.py: Python 3.9+ required (found %d.%d)" % sys.version_info[:2])

READONLY_TYPES = {"researcher", "brainstorm", "architecture-reviewer", "security-reviewer", "plan-verifier",
                  "code-reviewer", "feature-dev:code-reviewer", "Explore"}
SDD_TYPES = READONLY_TYPES | {"spec-creator", "implementation-planner", "implementer", "test-writer", "doc-writer"}
READ_CMDS = {"cat", "sed", "head", "tail", "nl", "less", "wc", "grep", "rg", "awk", "jq"}
PHASES = [("spec", {"spec-creator"}), ("plan", {"implementation-planner"}), ("impl", {"implementer", "test-writer"})]


def base(agent_type):
    """Agent type without its plugin namespace: transcripts say "sdd-engineering:implementer"."""
    return (agent_type or "").rsplit(":", 1)[-1]


def load(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def content(m):
    msg = m.get("message")
    return msg.get("content") if isinstance(msg, dict) else None


def human_text(m, sidechain_ok=False):
    """Text of a real human prompt, or None (tool results, meta, harness notifications)."""
    if m.get("type") != "user" or m.get("isMeta") or (m.get("isSidechain") and not sidechain_ok):
        return None
    c = content(m)
    if isinstance(c, list):
        if any(b.get("type") == "tool_result" for b in c if isinstance(b, dict)):
            return None
        c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(c, str) or not c.strip():
        return None
    if c.lstrip().startswith("<") and "<command-name>" not in c:
        return None
    return c


def raw_user_text(m):
    """Text of a user-role message whatever its origin (also a task handed over by another session)."""
    if m.get("type") != "user":
        return None
    c = content(m)
    if isinstance(c, list):
        if any(b.get("type") == "tool_result" for b in c if isinstance(b, dict)):
            return None
        c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return c if isinstance(c, str) and c.strip() else None


def tool_uses(lines):
    seen, out = set(), []
    for m in lines:
        if m.get("type") != "assistant" or not isinstance(content(m), list):
            continue
        for b in content(m):
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("id") not in seen:
                seen.add(b.get("id"))
                out.append(b)
    return out


def tool_results(lines):
    out = {}
    for m in lines:
        c = content(m)
        if m.get("type") == "user" and isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    txt = b.get("content")
                    if isinstance(txt, list):
                        txt = "\n".join(x.get("text", "") for x in txt if isinstance(x, dict))
                    out[b.get("tool_use_id")] = (bool(b.get("is_error")), str(txt or ""))
    return out


def usage(lines):
    """Sum usage over API calls. One call spans several jsonl lines with the same message.id → count once."""
    seen, u, peak, model, turns = set(), collections.Counter(), 0, None, 0
    for m in lines:
        msg = m.get("message")
        if m.get("type") != "assistant" or not isinstance(msg, dict) or not msg.get("usage"):
            continue
        if msg.get("id") in seen:
            continue
        seen.add(msg.get("id"))
        x = msg["usage"]
        call = {"input": x.get("input_tokens", 0), "cache_read": x.get("cache_read_input_tokens", 0),
                "cache_creation": x.get("cache_creation_input_tokens", 0), "output": x.get("output_tokens", 0)}
        u.update(call)
        peak = max(peak, call["input"] + call["cache_read"] + call["cache_creation"])
        model = msg.get("model") or model
        turns += 1
    u = {k: u.get(k, 0) for k in ("input", "cache_read", "cache_creation", "output")}
    return u, peak, model, turns


def cache_hit(u):
    total = u["input"] + u["cache_read"] + u["cache_creation"]
    return u["cache_read"] / total if total else 0.0


def classify_error(text):
    s = text.lower()
    if "doesn't want to proceed" in s or "rejected" in s:
        return "user-rejected"
    if "hook" in s or "blocked by" in s or "denied by" in s:
        return "hook-denied"
    if "permission" in s:
        return "permission"
    if "exit code" in s:
        return "exit-code"
    return "other"


def bash_reads(cmd):
    """File paths read by cat/sed/head/grep… segments of a Bash command.
    ponytail: token heuristic, misses reads via variables or python -c; good enough to spot slice re-reads."""
    out = []
    for seg in re.split(r"&&|\|\||[;|\n]", cmd):
        try:
            toks = shlex.split(seg)
        except ValueError:
            continue
        if not toks or os.path.basename(toks[0]) not in READ_CMDS:
            continue
        for tok in toks[1:]:
            base = os.path.basename(tok)
            if (not tok.startswith("-") and not tok.endswith("/") and re.fullmatch(r"[\w@~.+/-]+", tok)
                    and "." in base.strip(".") and not re.fullmatch(r"[\d,.$p]+", tok)):
                out.append(tok)
    return out


def rel(path, cwd):
    return path[len(cwd) + 1:] if cwd and path.startswith(cwd + "/") else path


# ---------- discovery ----------

def iter_sessions(root, pattern):
    for d in sorted(glob.glob(os.path.join(os.path.expanduser(root), "*"))):
        if os.path.isdir(d) and fnmatch.fnmatch(os.path.basename(d), pattern):
            for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
                sid = os.path.basename(f)[:-6]
                yield {"id": sid, "slug": os.path.basename(d), "path": f,
                       "subagents": os.path.join(d, sid, "subagents")}


def mentions(lines, spec):
    rx = re.compile(r"\b" + re.escape(spec) + r"\b", re.I)
    # in human text "/SPEC-01-x.md" is usually a pasted diff or fixture path, not a reference to this run
    hx = re.compile(r"(?<![/\w])" + re.escape(spec) + r"\b", re.I)
    # a task handed over by another session is the first user message and does not look like a human prompt
    first = next((m for m in lines if raw_user_text(m) and not m.get("isMeta")), None)
    for h in [raw_user_text(first)] if first and human_text(first) is None else []:
        x = hx.search(h)
        if x:
            return "first message: " + h[max(0, x.start() - 40):x.end() + 40].replace("\n", " ")
    # a slash command run on this id (/run-plan TECH-10): the run itself, never foreign
    for m in lines:
        for a in re.findall(r"<command-args>(.*?)</command-args>", human_text(m) or "", re.S):
            if hx.search(a):
                cmd = re.search(r"<command-name>(.*?)</command-name>", human_text(m), re.S)
                return "command: " + ((cmd.group(1).strip() + " ") if cmd else "") + a.strip()[:60]
    for m in lines:
        h = human_text(m)
        x = h and hx.search(h)
        if x:
            return "prompt: " + h[max(0, x.start() - 40):x.end() + 40].replace("\n", " ")
    for b in tool_uses(lines):
        inp = b.get("input") or {}
        if b.get("name") == "Agent" and base(inp.get("subagent_type")) in SDD_TYPES and rx.search(str(inp.get("prompt", ""))):
            return "agent prompt: " + inp["subagent_type"]
        cmd = str(inp.get("command", ""))
        if b.get("name") == "Bash" and re.search(r"\bgit\b[^\n]*\bcommit\b", cmd) and rx.search(cmd):
            return "commit: " + cmd[:80]
    bx = re.compile(r"(?<![a-z0-9])" + re.escape(spec) + r"(?![0-9])", re.I)
    for m in lines:
        if bx.search(str(m.get("gitBranch") or "")):
            return "branch: " + m["gitBranch"]
    return None


def has_sdd_agent(s):
    for p in glob.glob(os.path.join(s["subagents"], "agent-*.meta.json")):
        try:
            with open(p, encoding="utf-8") as f:
                if base(json.load(f).get("agentType")) in SDD_TYPES:
                    return True
        except (OSError, ValueError):
            pass
    return False


def other_run_only(lines, spec):
    """SDD agent prompts of the session name other SPEC/TECH ids and never this one (a branch named after a run
    that the session did not work on, e.g. a TECH-11 run on docs/tech-10-cold-start-plan)."""
    rx = re.compile(r"\b" + re.escape(spec) + r"\b", re.I)
    prompts = [str((b.get("input") or {}).get("prompt", "")) for b in tool_uses(lines)
               if b.get("name") == "Agent" and base((b.get("input") or {}).get("subagent_type")) in SDD_TYPES]
    return any(re.search(r"\b(SPEC|TECH)-\d+\b", p, re.I) for p in prompts) and not any(rx.search(p) for p in prompts)


def select_sessions(root, arg, pattern, include_foreign=False, skipped=None):
    is_spec = bool(re.fullmatch(r"(SPEC|TECH)-\d+", arg or "", re.I))
    out = []
    for s in iter_sessions(root, pattern):
        if is_spec:
            lines = load(s["path"])
            s["matched_by"] = mentions(lines, arg)
            if s["matched_by"]:
                # only a human prompt names the run and no SDD agent ran: an unrelated session that quotes the id
                # or only its branch is named after the run while its SDD agents worked on another run
                s["foreign"] = ((s["matched_by"].startswith("prompt:") and not has_sdd_agent(s))
                                or (s["matched_by"].startswith("branch:") and other_run_only(lines, arg)))
                if s["foreign"] and not include_foreign:
                    if skipped is not None:
                        skipped.append({"id": s["id"], "matched_by": s["matched_by"]})
                    continue
                s["lines"] = lines
                out.append(s)
        elif s["id"] == arg:
            s["lines"], s["matched_by"] = load(s["path"]), "session id"
            out.append(s)
    for s in out:
        s["start"] = next((m.get("timestamp") for m in s["lines"] if m.get("timestamp")), "")
    return sorted(out, key=lambda s: s["start"])


# ---------- per agent ----------

def spawn_times(transcripts):
    """tool_use id → time of the Agent call, from the parent transcripts (the main session or another agent)."""
    out = {}
    for lines in transcripts:
        for m in lines:
            c = content(m)
            if m.get("type") == "assistant" and isinstance(c, list) and m.get("timestamp"):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task"):
                        out.setdefault(b.get("id"), m["timestamp"])
    return out


def active_intervals(start, lines):
    """(from, to) spans in which the agent worked. A gap that ends in a new message to the agent (SendMessage,
    notification) is waiting and left out; a gap that ends in a tool result is the tool running and counts.
    Only user and assistant lines count: attachment lines can carry the parent session's older timestamps."""
    out, prev = [], t(start)
    for m in lines:
        if m.get("type") not in ("user", "assistant") or not m.get("timestamp"):
            continue
        now, c = t(m["timestamp"]), content(m)
        woken = m["type"] == "user" and not (isinstance(c, list) and any(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in c))
        if prev and not woken and now > prev:
            out.append((prev, now))
        prev = now
    return out


def parse_agent(path, lines, session_id, spawned):
    aid = os.path.basename(path)[len("agent-"):-len(".jsonl")]
    meta_path = path[:-len(".jsonl")] + ".meta.json"
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    stamps = [m["timestamp"] for m in lines if m.get("timestamp") and m.get("type") in ("user", "assistant")]
    cwd = next((m.get("cwd") for m in lines if m.get("cwd")), "")
    u, peak, model, turns = usage(lines)
    uses, results = tool_uses(lines), tool_results(lines)

    prompt = next((h for h in (human_text(m, True) for m in lines) if h), "")
    # The report is the last SubagentHandback message when the agent handed one back; otherwise the
    # last assistant text (a short line after the handback is not the report).
    final, handback = "", ""
    for m in lines:
        c = content(m)
        if m.get("type") == "assistant" and isinstance(c, list):
            txt = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            if txt.strip():
                final = txt
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "SubagentHandback":
                    handback = (b.get("input") or {}).get("message", "") or handback
    final = handback or final

    tools, errors, reads, bash, failed, retried = collections.Counter(), collections.Counter(), [], [], set(), []
    for b in uses:
        name, inp = b.get("name"), b.get("input") or {}
        tools[name] += 1
        err, text = results.get(b.get("id"), (False, ""))
        if err:
            errors[classify_error(text)] += 1
        if name == "Read" and inp.get("file_path"):
            reads.append(rel(inp["file_path"], cwd))
        if name == "Bash":
            cmd = inp.get("command", "")
            bash.append(cmd)
            reads += [rel(p, cwd) for p in bash_reads(cmd)]
            if cmd in failed and cmd not in retried:
                retried.append(cmd)
            if err:
                failed.add(cmd)
    begin = spawned.get(meta.get("toolUseId")) or (stamps[0] if stamps else "")
    end = stamps[-1] if stamps else begin
    active = active_intervals(begin, lines)
    return {
        "id": aid, "session": session_id, "type": meta.get("agentType", "?"), "description": meta.get("description", ""),
        "parent": meta.get("parentAgentId"), "depth": meta.get("spawnDepth", 1),
        "background": meta.get("requestShape") == "background", "model": meta.get("model") or model,
        "start": begin, "end": end,
        "duration_s": int((t(end) - t(begin)).total_seconds()) if begin else 0,
        "active": active, "active_s": int(sum((en - st).total_seconds() for st, en in active)),
        "turns": turns, "usage": u, "processed": sum(u.values()), "peak_context": peak, "cache_hit": cache_hit(u),
        "tools": dict(tools), "errors": dict(errors), "retried_after_failure": retried,
        "reads": reads, "bash": bash, "prompt": prompt, "final_report": final,
    }


# ---------- digest ----------

def build_digest(root, arg, pattern, include_foreign=False):
    skipped = []
    sessions = select_sessions(root, arg, pattern, include_foreign, skipped)
    agents, out_sessions, review_rounds, seen_agents = [], [], 0, set()
    for s in sessions:
        lines = s["lines"]
        subs = {p: load(p) for p in sorted(glob.glob(os.path.join(s["subagents"], "agent-*.jsonl")))}
        spawned = spawn_times([lines, *subs.values()])
        sa = [parse_agent(p, sub_lines, s["id"], spawned) for p, sub_lines in subs.items()]
        sa = [a for a in sa if a["id"] not in seen_agents]  # the same agent id can sit in several sessions
        seen_agents.update(a["id"] for a in sa)
        agents += sa
        u, peak, model, turns = usage([m for m in lines if not m.get("isSidechain")])
        humans = [(m.get("timestamp", ""), h) for m in lines for h in [human_text(m)] if h]
        first = next((m for m in lines if raw_user_text(m) and not m.get("isMeta")), None)
        handed = bool(first) and s["matched_by"].startswith("first message")
        # the first message is the task; when another session handed it over and it is not a human prompt,
        # every human prompt in this session is an intervention
        interv = humans if handed and human_text(first) is None else humans[1:]
        types = {base(a["type"]) for a in sa}
        phase = [p for p, ts_ in PHASES if types & ts_ or (p == "impl" and any(("/impl" in h or "run-plan" in h) for _, h in humans))]
        for b in tool_uses(lines):
            for n in re.findall(r"SDD\([^)]*\):\s*review-(\d+)", str((b.get("input") or {}).get("command", ""))):
                review_rounds = max(review_rounds, int(n))
        out_sessions.append({
            "id": s["id"], "slug": s["slug"], "branch": next((m.get("gitBranch") for m in lines if m.get("gitBranch")), ""),
            "start": s["start"], "end": next((m["timestamp"] for m in reversed(lines) if m.get("timestamp")), ""),
            "phase": "+".join(phase) or "other", "model": model, "turns": turns, "usage": u,
            "processed": sum(u.values()), "peak_context": peak, "cache_hit": cache_hit(u),
            "prompts": len(humans), "matched_by": s["matched_by"], "foreign": bool(s.get("foreign")),
            "handed_over_task": raw_user_text(first)[:200] if handed else "",
            "interventions": [{"ts": ts_, "text": h[:200]} for ts_, h in interv],
        })
    agents.sort(key=lambda a: a["start"])

    # duplication
    by_path = collections.defaultdict(set)
    repeat, named = {}, {}
    for a in agents:
        c = collections.Counter(a["reads"])
        for p in c:
            by_path[p].add(a["id"])
        if any(n > 1 for n in c.values()):
            repeat[a["id"]] = {p: n for p, n in c.items() if n > 1}
        hit = sorted(p for p in c if p and p in a["prompt"])
        if hit:
            named[a["id"]] = hit
    bash_by_cmd = collections.defaultdict(set)
    for a in agents:
        for c in a["bash"]:
            bash_by_cmd[c].add(a["id"])

    # rework
    repeated = {}
    for s in out_sessions:
        c = collections.Counter(a["type"] for a in agents if a["session"] == s["id"])
        r = {k: n for k, n in c.items() if n > 1}
        if r:
            repeated[s["id"]] = r

    # parallelism
    par, serial = {}, []
    for s in out_sessions:
        sa = [a for a in agents if a["session"] == s["id"] and a["start"]]
        iv = sorted(span for a in sa for span in a["active"])
        wall, cur = 0.0, None
        for st, en in iv:
            if cur and st <= cur[1]:
                cur = (cur[0], max(cur[1], en))
            else:
                if cur:
                    wall += (cur[1] - cur[0]).total_seconds()
                cur = (st, en)
        if cur:
            wall += (cur[1] - cur[0]).total_seconds()
        par[s["id"]] = {"agent_wall_s": int(wall), "agent_sum_s": sum(a["active_s"] for a in sa)}
        groups = collections.defaultdict(list)
        for a in sa:
            groups[a["parent"]].append(a)
        for g in groups.values():
            for x, y in zip(g, g[1:]):
                if base(x["type"]) in READONLY_TYPES and base(y["type"]) in READONLY_TYPES and y["start"] >= x["end"]:
                    serial.append([x["id"], y["id"]])

    sub_total = sum(a["processed"] for a in agents)
    main_total = sum(s["processed"] for s in out_sessions)
    return {
        "run": arg, "sessions": out_sessions, "agents": agents, "skipped_sessions": skipped,
        "duplication": {
            "cross_agent_reads": {p: sorted(ids) for p, ids in sorted(by_path.items()) if len(ids) > 1},
            "repeat_reads": repeat, "prompt_named_reads": named,
            "cross_agent_bash": {c: sorted(ids) for c, ids in sorted(bash_by_cmd.items()) if len(ids) > 1},
        },
        "rework": {"repeated_types": repeated, "review_rounds": review_rounds,
                   "plan_verifier_runs": sum(base(a["type"]) == "plan-verifier" for a in agents)},
        "parallelism": {"per_session": par, "serial_readonly": serial},
        "totals": {
            "sessions": len(out_sessions), "agents": len(agents),
            "agents_by_type": dict(collections.Counter(a["type"] for a in agents)),
            "main_processed": main_total, "subagent_processed": sub_total,
            "subagent_cache_hit": cache_hit({x: sum(a["usage"][x] for a in agents) for x in ("input", "cache_read", "cache_creation")}),
            "orchestrator_share": main_total / (main_total + sub_total) if main_total + sub_total else 0.0,
            "interventions": sum(len(s["interventions"]) for s in out_sessions),
            "errors": sum(sum(a["errors"].values()) for a in agents),
        },
    }


# ---------- markdown ----------

def k(n):
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.1f}K" if n >= 1e3 else str(n)


def cut(s, n):
    s = (s or "").strip()
    return s if len(s) <= n else s[:n] + f"\n…[+{len(s) - n} chars]"


def render_md(d, excerpt=1500):
    T = d["totals"]
    o = [f"# Workflow digest: {d['run']}", "",
         f"Sessions {T['sessions']} · agents {T['agents']} · processed tokens main {k(T['main_processed'])} / "
         f"subagents {k(T['subagent_processed'])} (orchestrator {T['orchestrator_share']:.0%}, subagent cache hit {T['subagent_cache_hit']:.0%}) · "
         f"human interventions {T['interventions']} · tool errors {T['errors']}", "",
         "Processed = input + cache read + cache write + output, summed over API calls. Peak = largest single-call context.", "",
         "## Sessions", "", "| id | branch | matched by | phase | start | turns | processed | peak | cache hit | prompts |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in d["sessions"]:
        by = re.sub(r"\s+", " ", cut(s["matched_by"], 50)).replace("|", "/")
        o.append(f"| {s['id'][:8]} | {s['branch']} | {by} | {s['phase']} | {s['start'][:16]} | {s['turns']} | {k(s['processed'])} | "
                 f"{k(s['peak_context'])} | {s['cache_hit']:.0%} | {s['prompts']} |")
    for s in d["skipped_sessions"]:
        o.append(f"\nSkipped foreign session {s['id'][:8]} ({cut(s['matched_by'], 60)}); pass --include-foreign to keep it.")
    o += [f"\nSession {s['id'][:8]} was handed its task by another session: {cut(s['handed_over_task'], 120)}"
          for s in d["sessions"] if s["handed_over_task"]]
    o += ["", "## Agents (spawn order)", "",
          "| # | id | parent | d | type | model | bg | start | dur s | active s | turns | processed | peak | cache hit | tools | errors | retried |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, a in enumerate(d["agents"], 1):
        tools = ", ".join(f"{n}:{c}" for n, c in sorted(a["tools"].items(), key=lambda x: -x[1]))
        errs = ", ".join(f"{n}:{c}" for n, c in a["errors"].items())
        o.append(f"| {i} | {a['id'][:9]} | {(a['parent'] or a['session'][:8])[:9]} | {a['depth']} | {a['type']} | {a['model'] or ''} | "
                 f"{'y' if a['background'] else ''} | {a['start'][11:19]} | {a['duration_s']} | {a['active_s']} | {a['turns']} | {k(a['processed'])} | "
                 f"{k(a['peak_context'])} | {a['cache_hit']:.0%} | {tools} | {errs} | {len(a['retried_after_failure'])} |")
    D = d["duplication"]
    o += ["", "## Duplication", "", "Reads = Read tool + paths in cat/sed/head/grep Bash segments.", "", "### Files read by ≥2 agents", ""]
    o += [f"- `{p}` — {', '.join(ids)}" for p, ids in D["cross_agent_reads"].items()] or ["- none"]
    o += ["", "### Same file read ≥2× by one agent", ""]
    o += [f"- {a}: " + ", ".join(f"`{p}`×{n}" for p, n in m.items()) for a, m in D["repeat_reads"].items()] or ["- none"]
    o += ["", "### Files named in the agent's own prompt and then read", "",
          "Expected when the prompt says \"read X\"; waste when the prompt already pasted X's content.", ""]
    o += [f"- {a}: " + ", ".join(f"`{p}`" for p in ps) for a, ps in D["prompt_named_reads"].items()] or ["- none"]
    o += ["", "### Same Bash command in ≥2 agents", ""]
    o += [f"- `{cut(c, 120)}` — {', '.join(ids)}" for c, ids in D["cross_agent_bash"].items()] or ["- none"]
    R, P = d["rework"], d["parallelism"]
    o += ["", "## Rework", "", f"- review rounds (from `SDD(...): review-<n>` commits): {R['review_rounds']}",
          f"- plan-verifier runs: {R['plan_verifier_runs']}"]
    o += [f"- session {s[:8]}: " + ", ".join(f"{t_}×{n}" for t_, n in m.items()) for s, m in R["repeated_types"].items()]
    o += ["", "## Parallelism", ""]
    o += [f"- session {s[:8]}: active agent wall-clock {v['agent_wall_s']}s vs sum {v['agent_sum_s']}s" for s, v in P["per_session"].items()]
    o += [f"- serial read-only pair: {x} → {y}" for x, y in P["serial_readonly"]]
    o += ["", "## Human interventions", ""]
    o += [f"- {s['id'][:8]} {i['ts'][11:19]}: {cut(i['text'], 200)}" for s in d["sessions"] for i in s["interventions"]] or ["- none"]
    o += ["", "## Agent prompts and final reports", ""]
    for a in d["agents"]:
        o += [f"### {a['id'][:9]} · {a['type']} · {a['description']}", ""]
        if a["retried_after_failure"]:
            o += ["Retried after failure: " + "; ".join(f"`{cut(c, 100)}`" for c in a["retried_after_failure"]), ""]
        o += ["**Prompt**", "", "```text", cut(a["prompt"], excerpt), "```", "", "**Final report**", "", "```text",
              cut(a["final_report"], excerpt), "```", ""]
    return "\n".join(o)


def default_pattern(run=None):
    """Claude Code names a project directory after the working directory's path.
    A session id is unique, so with one given search every project directory: the run-plan session may live in the
    main checkout's project directory while the spec session lives in a worktree's (or the reverse).
    Otherwise match on the repository's own name, taken from the main checkout even when run inside a worktree,
    so the main directory and every worktree directory (name + '--claude-worktrees-...') match."""
    import subprocess
    if run and not re.fullmatch(r"(SPEC|TECH)-\d+", run, re.I):
        return "*"
    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        top = os.path.dirname(git("rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("/\\"))
        if not top:
            raise ValueError
    except Exception:
        try:
            top = git("rev-parse", "--show-toplevel")
        except Exception:
            top = os.getcwd()
    name = re.sub(r"[^A-Za-z0-9]+", "-", os.path.basename(top)).strip("-")
    return "*%s*" % name


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", nargs="?", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    ap.add_argument("--root", default="~/.claude/projects")
    ap.add_argument("--glob", default=None,
                    help="project directory pattern under --root; default: the current repository's name")
    ap.add_argument("--out")
    ap.add_argument("--excerpt", type=int, default=1500)
    ap.add_argument("--include-foreign", action="store_true",
                    help="keep sessions that only quote SPEC-NN / TECH-NN in a human prompt and ran no SDD agent")
    a = ap.parse_args()
    if not a.run:
        sys.exit("collect.py: pass SPEC-NN, TECH-NN or a session id (CLAUDE_CODE_SESSION_ID is not set)")
    pattern = a.glob or default_pattern(a.run)
    d = build_digest(a.root, a.run, pattern, a.include_foreign)
    if not d["sessions"]:
        sys.exit(f"collect.py: no session matches {a.run!r} under {a.root}/{pattern}")
    out = a.out or os.path.join(tempfile.gettempdir(), "workflow-retro", a.run)
    os.makedirs(out, exist_ok=True)
    for a_ in d["agents"]:
        a_.pop("reads"), a_.pop("bash"), a_.pop("active")
    with open(os.path.join(out, "digest.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    md = render_md(d, a.excerpt)
    with open(os.path.join(out, "digest.md"), "w", encoding="utf-8") as f:
        f.write(md)
    T = d["totals"]
    print(f"{out}/digest.md ({len(md) // 4} tokens approx)\n{out}/digest.json\n"
          f"sessions={T['sessions']} agents={T['agents']} main={k(T['main_processed'])} sub={k(T['subagent_processed'])}")


if __name__ == "__main__":
    main()
