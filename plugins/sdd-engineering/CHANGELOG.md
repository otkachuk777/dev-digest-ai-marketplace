# Changelog

## 1.18.0

From the ALMA SPEC-13 run-plan retro (`docs/workflow-retros/2026-12-22+spec-13-run.md`, proposals P2–P4; P1 is in quality-review 1.3.6):

- P2 `run-plan` Build: a docs step that touches more than about six files runs as two implementer prompts, one per document group.
- P3 `plan-reviewer`: new check 17, for every deleting path trace the first run after the switch (old data, no new state) with each external read failing.
- P4 `workflow-retro` `collect.py`: an agent's start is its `Agent` call, not the first transcript line (which can carry the parent session's start time); the digest adds `active s` without waits for new messages, and parallelism is computed from active time.

## 1.17.0

From an image-pipeline run-plan retro (`docs/workflow-retros/2026-12-22+spec-02.md`, proposals P1–P4):

- P1 `implementer`: when the caller's prompt says which `INSIGHTS.md` files exist, no `ls` for them (5 implementers hit a missing-file error although their prompt had the answer).
- P2 `run-plan` preflight: a Verify command that already fails on the base commit goes to the user before chunk 1, with a proposed substitute check.
- P3 `run-plan` G3: each decision item reads on its own in plain words: what happens, what each answer changes, the recommendation.
- P4 `plan-reviewer`: new check 16, rejected input must not pass through a skip or name-only check in the plan (a plan line let SVG content through and caused a stored XSS finding).

## 1.16.0

From the ALMA SPEC-13 design retro (`docs/workflow-retros/2026-12-21+spec-13-design.md`, proposals P1–P4):

- P1 `plan-reviewer`: every fix round runs a new plan-reviewer, never a resumed one; when this run and the previous one both have a `high` or `medium` finding in the same component or rule, the report ends with `## Scope question` (the simplest scope cut and its cost) for the owner before another fix round (a resumed reviewer ran 9 rounds, 15.42M tokens).
- P2 `implementation-planner`: an amendment after a review changes only the affected sections with `Edit`, lists them, and greps the plan for each change before reporting it; the caller starts a fresh planner per amendment round (22 full Writes and two reports of writes that never ran).
- P3 `spec-creator`: each question option states what it adds (new persistent state, a new deletion or ownership rule, or none); the recommendation is the simplest option that meets the need, and a `U<n>` improvement that adds state is never the default.
- P4 `path-guard.sh` (`plans` profile): `implementation-planner` may also write `docs/plans/<name>.md` (single path segment, `.md`) in the current repository, so it writes the caller-named plan path directly and the `copy to:` step is gone. The hook cannot see the caller's prompt, so it allows any such file in `docs/plans/`, not only the named one; everything else stays denied. Tests cover allowed and denied paths, including another repository and Windows paths.

## 1.15.0

From the ALMA SPEC-03 readability run-plan retro (`docs/workflow-retros/2026-12-17+spec-03-readability.md`, proposals P1–P4):

- `impl-status.sh`: an implemented SPEC whose plan's `- Source:` line names an `Amendment` reports `phase=setup` (not `done`) until the first `SDD(<ID>)` marker exists, then follows the markers; self-check added.
- `run-plan`: the no-heredoc rule in implementer prompts covers temporary mutations too (mutate with Edit, restore with Edit); for a large CSS file, "read once per rule you change, with a line range".
- `run-plan` Build: for a chunk with a "full gates" step the implementer returns after `task test` and `task lint`; the main session runs the full e2e in the background (one agent spent 1009 s and 3.36M tokens on it).
- `run-plan` Gate: a manual visual check handed to another session starts with `hc run … bash -lc claude`, with a warning that Playwright MCP may be missing and the repository's `@playwright/test` is the fallback.

## 1.14.5

From the SPEC-01 run-plan retro (`docs/workflow-retros/2026-12-16+spec-01.md`, proposals P1–P5, P7, P8):

- `implementer` and `run-plan` chunk prompt: a step that deletes, renames or overwrites paths is tested only against a `mkdtemp` sandbox, with an allow-list of deletable paths and `git status --short` after every red run (two real source directories were deleted by red runs).
- `implementer` and `run-plan`: every chunk report carries `Red runs` and `Mutation checks` lines; a report without them is re-run before the next chunk.
- `implementation-planner`: plan paths are repo-relative, no worktree path (15 "outdated path" overrides).
- `run-plan`: the orchestrator checks `INSIGHTS.md` once and passes the result in agent prompts instead of 19 agents running `ls`.
- `run-plan`: reviewer prompts state the owner's platforms; preflight runs the e2e smoke command and checks language server and test runners before chunk 1 (Astro 7.4 daemonizes under agent env vars).
- `spec-creator`: an EC with a data-dependent literal input states how the outcome was checked or describes the input by property.

## 1.14.4

From the ALMA SPEC-12 PR 2 run-plan retro (`docs/workflow-retros/2026-12-11+spec-12-pr2.md`, proposals P1–P4):

- `run-plan` review loop: a finding class that returns as a new major after two fix passes stops the loop; the owner chooses once between accepting the residual (a list repeated in later prompts as "owner-accepted, do not re-raise") and a redesign. At G3, a nit in a heuristic detector, filter or parser is marked "widening this has a cost" (four re-review rounds on one IP-literal class).
- `run-plan` review loop: for a detector or filter, the re-review prompt lists the spec row's input classes and one reviewer runs a cross-product probe and returns every bypassing class; fixers add the same table test.
- `implementation-planner`: a Verify line with a time or size bound names the worst-case fixture shape (input size, density, reference implementation), not only the bound (NFR-6 was tested on a 1-entry golden file).
- `run-plan` G3: a docs check runs after the code is frozen, queued while a fix or re-review round is open; one resumed doc-writer pass covers later changes to documented statements.

## 1.14.3

From the ALMA SPEC-12 PR 1 run-plan retro (`docs/workflow-retros/2026-12-11+spec-12-pr1.md`, proposals P1–P4, each a single observation):

- `run-plan`: for a plan over about 800 lines, implementer prompts list exact line ranges to read once, instead of "read in pages" (all five implementers re-read a 1,598-line plan 3–5 times).
- `run-plan` review loop: before `prove`, the main session tries to refute an `Unknown` with one `Grep` or `Read` of the reviewer's premise (a "HEAD logs a line" finding was refuted by the router's method allow-list).
- `implementation-planner`: a Verify mutation is "mutation → test expected red" and must be observable; comparisons get test rows on each side of the boundary and one past it; a name a step calls existing is grepped, a missing one becomes a "create" line (a nil-safe helper made one listed mutation unobservable; a plan named a builder that did not exist).
- `plan-reviewer`: new checks 14 (named things exist) and 15 (a Verify mutation can go red).

## 1.14.2

From the ALMA SPEC-11 amendment run-plan retro (`docs/workflow-retros/2026-12-11+spec-11-amend.md`, proposals P1–P4, each a single observation):

- `impl-status.sh`: when several plans name an id on their `- Source:` line, plans whose first id there is ours win over plans that only mention it (a TECH plan "follow-up to SPEC-11" was picked for `SPEC-11`); a note on stderr lists the candidates.
- `run-plan`: every implementer prompt repeats "Use Write/Edit for files, no shell heredocs" (two of four implementers used python heredocs although `implementer.md` forbids it).
- `run-plan` review loop: a finding that ends in a console error the e2e guard fails on (a duplicate React key) is `fix`, not `defer`, whatever severity the reviewer gave.
- `run-plan`: doc-writer prompts add a turn budget of about 25–40 and "read each file once, whole" (a docs-check run used 2.1M tokens by re-reading three files 3–5 times).

## 1.14.1

From the ALMA TECH-12 run-plan retro (`docs/workflow-retros/2026-12-10+tech-12.md`, proposals P1–P4, each a single observation):

- `run-plan`: user-facing messages (status, G3, questions) follow the language of the user's last prompt, not of the slash command (G3 had to be repeated in Ukrainian).
- `run-plan`: a step that records a red baseline for a numeric acceptance bar gets its own `chunk-<k>-red` commit, so plan-verifier can re-check the "before" number (it came back `Partially met` from a single `chunk-1` commit).
- `run-plan`: reviewer and plan-verifier prompts ask to list every check a denied command or write prevented; the main session runs those (`go mod tidy -diff` and a reviewer's mutation run stayed unverified).
- `implementer`: test-before-code covers every test a step lists (guard, equivalence, concurrency, shape tests), not only AC tests; four Step 2 tests were written after the production file and never ran red.

## 1.14.0

From the ALMA SPEC-11 run-plan retro (`docs/workflow-retros/2026-12-10+spec-11-run.md`):

- `run-plan`: Phase 4 step 1b, a UI change gets one full e2e run on the final tree before G3, with the pass count against the suite size in the Review log (a subset run hid an EC-19 regression until pass 2).
- `run-plan`: a `--docs` doc-writer prompt names the files or groups to check and what is out of scope; out-of-scope findings go back in its report (two unbounded runs cost 14.9M and 8.3M tokens).
- `plan-verifier`: a test cited only by name is not `Met`; it needs a run, a log or a read of its assertion, and a skipping subtest is `Partially met`.
- `implementer`: in a compiled language a red run that is only a compile error does not count; add the stub first and report the failing assertion.

## 1.13.0

From the ALMA SPEC-11 plan-reviewer test and the 17 fix rounds of the SPEC-11 docs PR (#83): on the first spec and plan version the agent found the four high defects that Copilot needed 11 rounds for, but a later pass missed three of its own earlier findings, and each fix batch created one to three new contradictions near the same text.

- `plan-reviewer`: every check now ends with a pass line that names what was examined and the source line that proves it; checks without evidence get a second pass from the other end (code and library source first) and are reported as `not verified`, never as "nothing found". The verdict lists the `not verified` checks.
- `plan-reviewer`: new optional input `previous:` (the last report); the agent re-checks its own earlier findings first and marks each closed, open, or closed with a new defect next to it.
- `plan-reviewer`: new checks 12 (a contract rule against an allowed degraded state) and 13 (state that crosses a parser or block boundary); check 6 also tests every schema limit against the longest spec example; check 7 tests the whole range, with each free variable growing without bound; check 11 requires a peak to be read after the whole workload in a clean process, with no stale artefact able to satisfy it.
- Model test (ALMA SPEC-11, Sonnet instead of the opus default): on the first spec and plan version Sonnet found 2 of the 4 high defects Opus found (first-failure wait, shared lifetime across sets) and missed the Runner wiring and the empty-builder panic; on the later PR branch it missed the defects that the later Opus passes and Copilot found (a stale load replacing a newer one, backslash doubling in the re-parse). It also found defects Opus did not (an untested analyser pin, prewarm CPU contention). The default stays `model: opus`; a Sonnet pass is a cheaper second opinion, not a replacement.

## 1.12.0

From the ALMA SPEC-11 design retro (`docs/workflow-retros/2026-12-09+spec-11-design.md`, P1–P3, P5). The SPEC-11 docs PR took 11 Copilot rounds and 23 real findings; 16 were in the first spec and plan, 7 came from unreviewed fix rounds, and one more High arrived after the merge.

- New agent `plan-reviewer` (read-only, opus, fresh context): reviews the spec and the plan before the docs PR and every fix diff before its push, with 11 checks drawn from those findings — degraded states with an exit, shared lifetimes, stamps from the read they describe, wiring from each entry point, library edges in the pinned source, names and numbers across spec, contract and plan, worst-case invariants, no limit hiding a required item, persistence across reloads, waits over parallel work, measurements at the right step. The loop ends at no high or medium finding. Added to `readonly-bash-guard.sh` (P1).
- `implementation-planner`: the adversarial pass also covers degraded states, shared lifetime, stamps, waits over parallel work, wiring, library edges and where measurements run; the `Gate:` line names `plan-reviewer`; the brainstorm prompt asks for failure modes of a dependency (P2, P5).
- `spec-creator`: self-check item 13, limits and contracts agree and no limit hides a required item (now 13/13); research requests about a dependency ask for its failure modes (P3, P5).
- `run-plan` docs gate and the README flow name `plan-reviewer`.

## 1.11.0

From the ALMA TECH-10 run-plan retro (`docs/workflow-retros/2026-12-08+tech-10.md`, P1–P4):

- `implementer`: the red run is a gate before the first edit of a non-test file in a step; production code written first is reverted, the tests are run red, then it is re-applied; a later mutation check is a Deviation, not a substitute (P1).
- `implementer`: absence tests (no I/O, no call, no goroutine) never rely on `Gosched`, sleeps or "nothing yet"; they synchronise on an event that must come first, and the mutation fails N/N under the runner's repeat flag (P2).
- `run-plan` G3: Follow-ups go under a heading that says they need no decision for the merge, and the message ends with a numbered "Decisions needed" list (P3).
- `workflow-retro` (`collect.py`): agent types are compared without their plugin namespace, so namespaced SDD agents count for foreign-session detection, agent-prompt matching, the phase, serial read-only pairs and plan-verifier runs (they read 0 before); a slash command whose `<command-args>` name the id matches as `command:`; a branch-only match is foreign when the session's SDD agent prompts name only another id (P4).

## 1.10.5

- `plan-verifier`: a numeric NFR row reports the measured value next to the limit; a test that asserts the limit and prints no number is `Partially met — no measured value`. `implementer` report gets a `Measured:` line and the performance test logs the value (issue #37).
- `implementation-planner`: each step has `Mechanical: yes | no` (one file, no design decision, no new test logic). `run-plan` runs a chunk whose steps are all mechanical on haiku and redoes it on sonnet after an error, Deviation or failing Verify (issue #43).

## 1.10.4

`workflow-retro` (`collect.py`):

- Agent rows are deduplicated by agent id across sessions; a session that names the run only in a human prompt and ran no SDD agent is skipped and listed, `--include-foreign` keeps it; the Sessions table shows `matched by` (issue #27).
- A task handed over by another session (first user message that is not a human prompt) matches `TECH-NN` / `SPEC-NN`; the real prompts after it count as interventions, and the digest records the handed-over task (issue #31).
- A `git commit` whose message names `SPEC-NN` / `TECH-NN`, or a branch named after it, also matches; before only `SDD(SPEC-NN)` commits did (issue #36).

## 1.10.3

`implementation-planner`:

- Step 3: a test helper or fake wrapping a production port states the behavior it keeps and one test proving it, plus a parity test for a fake repository (issue #29). Tests inside a module are checked against the dependency-rule config and given an allowed test directory (issue #38). Every Verify command is checked against the real script, and each step lists `Read first:` files (issue #42). A numeric NFR bound puts its benchmark in the step that builds the design (issue #39).
- Brainstorm prompt: a numeric bound is quoted with its volume (issue #39).
- Step 4: a write probe before a parallel fan-out into sibling worktrees (issue #40); chunks that cross more than two layers or add about 12 tests are split, and the implementer reads each file once (issue #33).

## 1.10.2

- `run-plan` Phase 2: the main session runs the plan's clean-state chain (remove generated dirs, frozen install, lint, typecheck, test, build) before plan-verifier `pass: 1` and hands over the output; the verifier stays read-only (issue #23).
- `run-plan` Phase 1: reviewer and plan-verifier prompts end with a guard-hook rejection rule: use Read/Grep or a narrower command, never retry the same input (issues #26, #28, #34).
- `run-plan` review loop: the main session does not edit files under review while reviewers run; for an uncommitted tree the reviewer prompts say to use `git status` / `git diff` and read untracked files (issue #30).

## 1.10.1

- `implementer` Step 1 and the `run-plan` implementer prompt: the first tool call is `ls <module>/INSIGHTS.md`; an existing file is read whole, and "did not check" is a failed step. In SPEC-10 chunk 1 skipped INSIGHTS because "if none apply, say so" read as an exit (SPEC-10 run retro P1).
- `run-plan` Phase 2: when the main session has already run a Verify command on the same commit, the plan-verifier gets the log path and commit and cites it instead of re-running; it runs only commands without a log (SPEC-10 run retro P4).

## 1.10.0

- `spec-creator` Round 1 step 6: when a feature adds, moves or resizes UI elements, ask whether the owner has seen a rendered mock at desktop and phone widths; if not, "build a throwaway mock first" is the first blocking question. In SPEC-10 a mock shown after approval found two layout problems and forced 12 new ACs and a second planner round.
- `spec-creator` self-check item 12: an edge case about what different users see, or one that depends on state, names its governing AC (including kept ACs of a superseded spec) and states its preconditions. Self-check is now `12/12`.
- `implementation-planner` Step 3: for a spec that amends earlier ACs, read each affected test whole and list every assertion the change makes false (`file:line → new expectation`), also inside blocks that otherwise stay.

## 1.9.0

- `run-plan` Phase 0 step 0, a docs gate: the approved SPEC and plan go into a separate docs PR before any code, and its PR review (for example GitHub Copilot) is closed first; only the user may waive it. In SPEC-09 four plan defects were found by a PR review after chunks were running and two had reached code. `implementation-planner`'s final report names the gate on the line before `Next:`.

## 1.8.0

- `run-plan` review loop: an `Unknown` finding is `prove`d by a confirming test written in fix mode (red → finding, green → closed); only the user may accept it without a test, recorded in the Review log (SPEC-09 retro P2). Round 1 covers every group including IaC and docs; new round 1b, a second adversarial-only `code-reviewer` at effort high for groups marked `complex: yes` (SPEC-09 retro P3). Needs `quality-review` 1.3.0 for the adversarial-only mode.
- `implementation-planner`: adversarial design pass in Step 1a for every stateful, timed or wire-field step (lifecycle, time capture, encodings, read-then-write condition, serialized names with a marshal test, 320 px), a Final check line and a `complex` column in the group table (SPEC-09 retro P4). The final report ends with `Next: the user types /sdd-engineering:run-plan <ID>`, since `run-plan` cannot be started by the main session (SPEC-09 retro P9).
- `spec-creator`: visible UI without a design reference makes Round 1 ask for a UX brainstorm with 2–3 placement options first, no placement AC before the user picks, and an EC for 320 px reflow (SPEC-09 retro P5).
- `implementer`: no red run before the first production write → `Status: partial — fail-proof missing`; a later mutation check is reported separately as mutation sensitivity; `Read` a file before `Edit`/`Write` (SPEC-09 retro P6).
- `plan-verifier`: an AC/EC about concurrency, ordering, expiry or a time window is `Met` only with a test that controls the order, else `Partially met — order not controlled` (SPEC-09 retro P8).
- `path-guard.sh`: same sibling-worktree fix as `quality-review` 1.3.0 (shared copy, SPEC-09 retro P7).

## 1.7.1

- `run-plan`: `git add <path>` for each new file from the implementer's report before `git commit -- <paths>`; the commit failed on an untracked test file in the first chunk (SPEC-05 retro P1).
- `implementation-planner`: when a spec amends earlier ACs, `grep` the module's tests for them and list each test that must change with its new assertion, instead of "existing tests stay green"; three SPEC-04 loop tests contradicted the new AC and were found only by a red suite (SPEC-05 retro P2).
- `implementation-planner`: two steps share a chunk only when together they touch at most 2 packages and one is mechanical; a scan-engine step plus a catalog/schema/runner step peaked at 169k context (SPEC-05 retro P3).
- `plan-verifier` and `run-plan` gate: an item with a numeric bound names the worst-case input and confirms the test sets it, else `Partially met`; a Sunday-nightly request-count bound was verified on a case that might not set the flag (SPEC-05 retro P4).

## 1.7.0

- `implementation-planner`: a chunk that wraps a third-party library behind an app-owned port lists one test that runs the real library and the library's lifecycle constraints, not only mocks or a fake client; an adapter that passed its mocked tests and fake-client end-to-end run would have failed every returning user on an uninitialised cache (SPEC-08 retro P1).
- `implementation-planner`: a step that makes a constructor argument or config field required lists every caller by `grep`, including env- or tag-gated integration tests, with the command that runs each; one such caller was left red because the integration run was out of the plan (SPEC-08 retro P2).
- `implementer`: never weaken a gate (accessibility or lint exclusion, `skip`, `eslint-disable`, loosened threshold) to get green; fix the cause or report a deviation. An axe `exclude` had hidden a real contrast failure (SPEC-08 retro P3).
- `implementation-planner`: a step that creates more than about 12 new files gets a chunk of its own; one core chunk with 20 new files ran 47 turns, 5.7M tokens and 166k peak context (SPEC-08 retro P5).

## 1.6.0

- `implementer`: create and change files only with `Write` / `Edit`, never Bash heredocs, `python -` or `sed -i`; if `Write` / `Edit` is refused, stop and report. Bash heredocs failed with `unexpected EOF`, a Python heredoc turned `\b` into a backspace in a test regex, and Bash writes skip the format hooks (SPEC-06 retro P1).
- `implementer`: the inline Fail-proof shows a red run per step before the step's first production-file write; production code written first is a Deviation (SPEC-06 retro P2).
- `spec-creator`: the next SPEC number is the max across this tree, every `git worktree list` path and `git log --all` spec files, so parallel sessions no longer pick the same number (SPEC-06 retro P3).
- `spec-creator`: NFRs with a size, time or viewport budget are checked against the ACs at their largest data (all expanded, max values) in discovery and self-check item 5; a clash is a question for the user (SPEC-06 retro P4).
- `implementation-planner`: the plan is always written to `~/.claude/plans/`; a repository path from the caller becomes a `copy to: <repo path>` line in the report, since the path guard blocks repo writes (SPEC-06 retro P7).

## 1.5.3

- `implementer`: run formatters in check mode only; a write-mode formatter (`pnpm format`) on a CRLF checkout rewrote the line endings of every file in `web/` (SPEC-04 retro P1).
- `implementation-planner`: a step that edits more than about 8 non-test files or crosses 3 packages gets a chunk of its own; two such steps in one chunk ran 45-48 turns and 5.5M tokens (SPEC-04 retro P3).
- `run-plan` Gate: run the toolchain probes as the last call before the plan-verifier launch, in the same turn; a probe from before a long wait is stale (SPEC-04 retro P5).
- `workflow-retro` `collect.py`: a session id is searched in every project directory, and `SPEC-NN` / `TECH-NN` match on the main repository's name even when run from a worktree. Before, the run-plan session stored under the main checkout's project directory was missed from a worktree, so the digest reported only the spec and plan sessions (SPEC-04 retro P6).

## 1.5.2

- `run-plan` Commits: a `chunk-<k>` commit body carries the implementer's Deviations and the next chunk's notes (≤10 lines), so a resumed session reads them from `git log` instead of a scratchpad that did not survive.
- `run-plan` Build: every agent prompt ends with a "Return ≤25 lines" rule (status, per-id result, files, commands; detail in the scratchpad) to keep the orchestrator's share and peak context down.
- `run-plan` review loop: a fix-mode prompt for UI code names the e2e specs the fix can affect and the e2e command; the implementer runs them before returning and no other agent uses the same port meanwhile.

## 1.5.1

- `run-plan` "Where are we?" starts with `git worktree list` and runs `impl-status.sh` and all git commands from the matching worktree, so a resume from the main checkout no longer reports `blocked-spec`.
- `run-plan` Gate re-runs the cheap toolchain probes (`docker info`, `gcc --version` with the resolved PATH) before plan-verifier, and on any resume, instead of launching the verifier into a stopped dependency.
- `run-plan` "Git in a worktree": agent prompts name the `powershell.exe -NoProfile -Command "git -C <worktree> …"` fallback, since subagents have no PowerShell tool.

## 1.5.0

- `run-plan` model table for the Claude 5.5 generation: security-reviewer round 1 runs on sonnet with effort `high` instead of opus; every reviewer in re-review rounds, plan-verifier `pass: 2` and doc-writer run on haiku. implementer, test-writer, plan-verifier `pass: 1` and round-1 architecture and code review stay on sonnet. Opus stays with spec-creator and implementation-planner.
- `implementation-planner` runs brainstorms on the agent's default (sonnet, effort `high`) and no longer passes `model`.
- `spec-creator` passes `model: "haiku"` to `repo` research requests; `external` and `both` keep sonnet.
- `workflow-retro` rubric: model fit `up` / `down` covers haiku and effort, one tier at a time.

## 1.4.0

- `run-plan` Phase 0 preflights the plan's Verify toolchain from the worktree before Build: each distinct Verify command (race detector, vulnerability scanner, integration task) is dry-run once on the smallest target, and a tool or flag error stops the run before chunk 1 instead of surfacing mid-chunk.
- `implementer`: a formatter or lint check passes only when its output is empty; a listed file, including `<standard input>` from a piped check such as `tr -d '
' < f | gofmt -l`, is a failure to fix before reporting.
- `workflow-retro` (`collect.py`) reads transcripts and writes `digest.md` / `digest.json` as UTF-8, so it no longer crashes on Windows (cp1252) on characters such as `≥`.
- `workflow-retro` (`collect.py`) takes an agent's final report from its last `SubagentHandback` message when there is one, instead of the last assistant text line after it.
- `path-guard.sh`: same worktree fix as `quality-review` 1.1.1 (shared copy).

## 1.3.0

- `run-plan` builds technical plans (tooling, scaffolding, refactor, infrastructure) without a spec. `implementation-planner` gives such a plan an id `TECH-NN` on its `- Source:` line (the caller's, else the next free number); `run-plan TECH-NN` (or the plan path) runs the same build, gate, review and final phases with `SDD(TECH-NN): <phase>` commits and a `feat/tech-nn-<slug>` branch. plan-verifier checks the plan alone, G3 shows the plan's Done-when items and marks the archived plan `- Plan status: implemented`, and the squash uses a fitting type (`build`, `chore`, `refactor`, `ci`). A review finding that would change behavior goes to the user.
- `impl-status.sh` accepts `TECH-NN`; a plan's Source id must now end at a non-digit, so `SPEC-07` no longer matches `SPEC-070`-style ids by prefix and `TECH-NN` works without a slug.
- `workflow-retro` (`collect.py`) accepts `TECH-NN`.

## 1.2.0

- Polyglot stacks. `implementer` finds Verify commands in order: the plan, the project docs, the task runner (`Taskfile.yml`, `Makefile`, `justfile`) or `package.json` scripts, then the toolchain default for the module's manifest (`go test ./...` and `go vet ./...` for `go.mod`, `pytest`, `cargo test`). It no longer stops with "no test command" on a Go or Python module. Go examples for Skeleton stubs, AC test names and per-step test runs.
- `implementer` and `implementation-planner` apply a stack skill only to files in that stack. The TypeScript skills of `engineering-paved-path` are listed as `not applicable — <stack>` for Go, Python or Rust files, whose rules come from the repository's docs and neighbouring code.
- `run-plan` archives the plan to the first directory in `SDD_PLAN_DIRS` when it is set.
- `ears-spec`: the `it` layer is any integration test against a real database or emulator, not only Postgres.
- `readonly-bash-guard.sh` also denies Go, Yarn, Python and Rust write shapes: `go get|install|generate|fmt|fix`, `go mod tidy|vendor|edit|init`, `go work init|use|edit|sync`, `go build|test -o <file>` (only `-o /dev/null` passes), `gofmt|goimports -w`, `golangci-lint --fix`, `yarn add|install|…`, `pip install`, `uv add|sync|lock`, `poetry add|install|lock`, `cargo add|install|update|fix` and `cargo fmt` without `--check`. `go test|vet|build ./...`, `go mod graph|why|verify`, `task`/`make` targets, `pytest` and `cargo test|clippy` stay allowed.
- `path-guard.sh`: the `tests` profile accepts Go and Python test files (`*_test.go`, `test_*.py`, `*_test.py`, `conftest.py`) and `testdata/` directories; the `docs` profile also protects every plan archive named in `SDD_PLAN_DIRS`.
- Hooks run their scripts as `bash "<script>"`, so they no longer depend on the shebang or the executable bit, and the repository's `.gitattributes` checks scripts out with LF on every platform. A guard with CRLF line endings crashed outside Git for Windows' bash, and a crashed hook does not block the tool call.
- `path-guard.sh` works on Windows. It took a `C:\…` path from Claude Code (and git's `C:/…` root) as relative, so on Windows it denied specs and plans to `spec-creator` and `implementation-planner` and allowed `doc-writer` into the protected plan archives. Paths are now compared in POSIX form via `cygpath` when it is available.

## 1.1.0

- `spec-creator` no longer finishes a spec while a mandatory requirement has no acceptance criterion. Every "must" / "shall", Goal, User-story outcome and stated limit needs an AC that tests it; a requirement that cannot be made testable stays a blocking open question (no invented number), the spec stays `draft` and the report says `Not finished`. The final report now lists `Requirements: <covered>/<total> covered by an AC`, and the self-check has an eleventh item for it.
- Evals: two new cases for this behaviour (nine in total; the seven existing cases are unchanged), and a `fileMatches` check in the eval runner.

## 1.0.0

- Initial release of the Spec Driven Development workflow: `spec-creator`, `implementation-planner`, `implementer`, `plan-verifier`, and the skills `run-plan`, `ears-spec`, `workflow-retro`, `engineering-insights`.
- `run-plan` is the generalised `impl` orchestrator. It uses the reviewers and writers of `architecture-review` and `quality-review`, and the `researcher` and `brainstorm` agents of `research-tools`.
- No project paths: agents take explicit inputs and discover the repository's own docs, test locations and commands. `engineering-insights` discovers modules instead of using a fixed list.
- Plugin-level hooks scoped by `agent_type`: read-only Bash guard, path guard (specs and plans), sub-agent type guard, view-only browser guard.
- Behaviour evals: five positive and two negative cases.
