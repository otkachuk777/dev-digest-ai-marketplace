#!/usr/bin/env bash
# Self-check for path-guard.sh: only the named agents are restricted, each profile allows its own
# locations and denies everything else.
set -uo pipefail
S="$(cd "$(dirname "$0")" && pwd)"
G="$S/path-guard.sh"
FAIL=0
REPO=$(mktemp -d); git -C "$REPO" init -q; cd "$REPO" || exit 1
ARGS=(test-writer=tests doc-writer=docs implementation-planner=plans spec-creator=specs)

# run <agent_type|-> <file>: prints "deny" when the guard emits a decision, else "allow"
run() {
  local json
  if [ "$1" = "-" ]; then json=$(jq -nc --arg f "$2" '{tool_input:{file_path:$f}}')
  else json=$(jq -nc --arg f "$2" --arg a "$1" '{agent_type:$a,tool_input:{file_path:$f}}'); fi
  [ -n "$(printf '%s' "$json" | "$G" "${ARGS[@]}")" ] && echo deny || echo allow
}
check() { # <agent> <file> <allow|deny>
  local got; got=$(run "$1" "$2")
  if [ "$got" = "$3" ]; then echo "ok   $3  $1 $2"; else echo "FAIL expected $3, got $got: $1 $2"; FAIL=1; fi
}

# ---- scoping ---------------------------------------------------------------
check -                         "$REPO/src/app.ts" allow
check other-plugin:implementer  "$REPO/src/app.ts" allow
check quality-review:test-writer "$REPO/src/app.ts" deny
check test-writer               "$REPO/src/app.ts" deny

T=quality-review:test-writer
check $T "$REPO/src/app.test.ts" allow
check $T "$REPO/src/app.test.tsx" allow
check $T "src/app.spec.js" allow
check $T "$REPO/test/helpers/db.ts" allow
check $T "$REPO/pkg/__tests__/a.ts" allow
check $T "$REPO/pkg/__fixtures__/data.json" allow
check $T "$REPO/e2e/flows/01-login.flow.json" allow
check $T "$REPO/backend/internal/scan/parse_test.go" allow
check $T "$REPO/backend/internal/scan/testdata/marketplace.json" allow
check $T "$REPO/api/tests/test_routes.py" allow
check $T "$REPO/api/app/test_routes.py" allow
check $T "$REPO/api/app/routes_test.py" allow
check $T "$REPO/api/conftest.py" allow
check $T "$REPO/backend/internal/scan/parse.go" deny
check $T "$REPO/backend/go.mod" deny
check $T "$REPO/api/app/routes.py" deny
check $T "$REPO/api/app/latest_test.go.bak" deny
check $T "$REPO/src/app.ts" deny
check $T "$REPO/package.json" deny
check $T "$REPO/CLAUDE.md" deny
check $T "$REPO/src/../src/app.ts" deny
check $T "/etc/passwd" deny

D=quality-review:doc-writer
check $D "$REPO/docs/architecture.md" allow
check $D "$REPO/docs/adr/0001-choice.md" allow
check $D "$REPO/pkg/docs/README.md" allow
check $D "$REPO/README.md" allow
check $D "$REPO/pkg/README.md" allow
check $D "$REPO/docs/plans/x.md" deny
check $D "$REPO/docs/cc-plans/x.md" deny
check $D "$REPO/specs/SPEC-01-a.md" deny
check $D "$REPO/pkg/specs/SPEC-01-a.md" deny
check $D "$REPO/CLAUDE.md" deny
check $D "$REPO/pkg/INSIGHTS.md" deny
check $D "$REPO/AGENTS.md" deny
check $D "$REPO/.claude/agents/x.md" deny
check $D "$REPO/src/app.ts" deny
export SDD_PLAN_DIRS="docs/architecture/plans/ docs/plans"
check $D "$REPO/docs/architecture/plans/2026-10-21+spec-01-a.md" deny
check $D "$REPO/docs/architecture/06-hld.md" allow
unset SDD_PLAN_DIRS
check $D "$REPO/docs/architecture/plans/2026-10-21+spec-01-a.md" allow

P=sdd-engineering:implementation-planner
check $P "$HOME/.claude/plans/my-plan.md" allow
check $P "$HOME/.claude/plans/sub/my-plan.md" deny
check $P "$HOME/.claude/plans/my-plan.txt" deny
check $P "$REPO/docs/plans/x.md" allow
check $P "$REPO/docs/plans/2026-12-21+spec-13-design.md" allow
check $P "docs/plans/relative.md" allow
check $P "$REPO/docs/plans/sub/x.md" deny
check $P "$REPO/docs/plans/x.txt" deny
check $P "$REPO/docs/plans/../x.md" deny
check $P "$REPO/docs/cc-plans/x.md" deny
check $P "$REPO/docs/x.md" deny
check $P "$REPO/pkg/docs/plans/x.md" deny
check $P "$REPO/plans/x.md" deny
check $P "$REPO/specs/SPEC-01-a.md" deny
check $P "$REPO/src/app.ts" deny
check $P "/etc/passwd" deny
check $P "$HOME/.claude/settings.json" deny

SP=sdd-engineering:spec-creator
check $SP "$REPO/specs/SPEC-01-login.md" allow
check $SP "$REPO/api/specs/SPEC-12-rate-limit.md" allow
check $SP "$REPO/docs/designs/extracted/home-screen.html" allow
check $SP "$REPO/specs/notes.md" deny
check $SP "$REPO/specs/SPEC-1-short.md" deny
check $SP "$REPO/src/app.ts" deny

# a linked worktree nested in the session repo (run-plan: .claude/worktrees/<name>) is matched from
# its own root, so its docs/ are documentation and its .claude/ is still agent configuration
git -C "$REPO" -c user.name=t -c user.email=t@t commit -q --allow-empty -m init
git -C "$REPO" worktree add -q "$REPO/.claude/worktrees/wt" -b wt 2>/dev/null
WT="$REPO/.claude/worktrees/wt"
check $D "$WT/docs/adr/0001-choice.md" allow
check $D "$WT/backend/README.md" allow
check $D "$WT/docs/plans/x.md" deny
check $D "$WT/.claude/agents/x.md" deny
check $D "$WT/CLAUDE.md" deny
check $SP "$WT/specs/SPEC-01-login.md" allow
mkdir -p "$REPO/.claude/worktrees/plain/docs"
check $D "$REPO/.claude/worktrees/plain/docs/x.md" deny
OTHER=$(mktemp -d); git -C "$OTHER" init -q
check $D "$OTHER/docs/x.md" deny
check $P "$OTHER/docs/plans/x.md" deny
rm -rf "$OTHER"

# a SIBLING linked worktree (same --git-common-dir, session cwd in another worktree) is matched from
# its own top level; a different repository or a plain folder next to the cwd stays outside
git -C "$REPO" worktree add -q "$REPO/.claude/worktrees/a" -b wta 2>/dev/null
git -C "$REPO" worktree add -q "$REPO/.claude/worktrees/b" -b wtb 2>/dev/null
pushd "$REPO/.claude/worktrees/a" >/dev/null || exit 1
B="$REPO/.claude/worktrees/b"
check $D  "$B/docs/x.md" allow
check $D  "$B/backend/README.md" allow
check $D  "$B/docs/new-dir/deep/x.md" allow
check $D  "$B/.claude/x.md" deny
check $D  "$B/docs/plans/x.md" deny
check $D  "$B/CLAUDE.md" deny
check $D  "$B/src/app.ts" deny
check $SP "$B/specs/SPEC-01-login.md" allow
check $T  "$B/src/app.test.ts" allow
check $T  "$B/src/app.ts" deny
check $D  "$REPO/.claude/worktrees/plain/docs/x.md" deny
OTHER=$(mktemp -d); git -C "$OTHER" init -q
check $D  "$OTHER/docs/x.md" deny
rm -rf "$OTHER"
popd >/dev/null

# a symlink inside the repository must not lead the agent outside it
OUT=$(mktemp -d); ln -s "$OUT" "$REPO/escape"
check $T "$REPO/escape/evil.test.ts" deny
rm -rf "$OUT"

# Windows paths (Claude Code on Windows passes C:\…): same verdicts as the POSIX form
if command -v cygpath >/dev/null; then
  W=$(cygpath -w "$REPO")
  check sdd-engineering:spec-creator "$W\\specs\\SPEC-01-login.md" allow
  check sdd-engineering:spec-creator "$W\\src\\app.ts" deny
  check quality-review:doc-writer "$W\\docs\\guide.md" allow
  check quality-review:doc-writer "$W\\docs\\plans\\x.md" deny
  check quality-review:test-writer "$W\\backend\\scan_test.go" allow
  check quality-review:test-writer "C:\\Windows\\evil.test.ts" deny
  check sdd-engineering:implementation-planner "$(cygpath -w "$HOME")\\.claude\\plans\\my-plan.md" allow
  check sdd-engineering:implementation-planner "$W\\docs\\plans\\my-plan.md" allow
  check sdd-engineering:implementation-planner "$W\\src\\app.ts" deny
else
  echo "skip Windows path cases (no cygpath)"
fi

# unknown profile fails closed
out=$(jq -nc --arg f "$REPO/x" '{agent_type:"a",tool_input:{file_path:$f}}' | "$G" a=nonsense)
[[ "$out" == *"unknown profile"* ]] && echo "ok   unknown profile denied" || { echo "FAIL unknown profile: $out"; FAIL=1; }

# without jq: a guarded agent is blocked, others keep working
NOJQ=$(mktemp -d); for t in grep sed head git; do printf '#!/bin/sh\nexec "%s" "$@"\n' "$(command -v $t)" > "$NOJQ/$t"; chmod +x "$NOJQ/$t"; done
out=$(printf '{"agent_type":"quality-review:test-writer","tool_input":{"file_path":"x"}}' | env PATH="$NOJQ" /bin/bash "$G" "${ARGS[@]}" 2>&1); code=$?
if [ $code -eq 2 ] && [[ "$out" == *"brew install jq"* ]]; then echo "ok   no-jq blocks a guarded agent (exit 2)"; else echo "FAIL no-jq guarded: exit $code, out: $out"; FAIL=1; fi
out=$(printf '{"tool_input":{"file_path":"x"}}' | env PATH="$NOJQ" /bin/bash "$G" "${ARGS[@]}" 2>&1); code=$?
if [ -z "$out" ] && [ $code -eq 0 ]; then echo "ok   no-jq does not block the main session"; else echo "FAIL no-jq main: exit $code, out: $out"; FAIL=1; fi
rm -rf "$NOJQ" "$REPO"

exit $FAIL
