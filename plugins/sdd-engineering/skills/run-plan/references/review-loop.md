# Review loop (Phase 3 of run-plan)

Goal: zero blocking findings in at most 3 rounds, without re-reviewing code that already passed and without fix/re-flag ping-pong.

## Round n

### 1. Review

While review agents run, the main session does not edit files under review: collect all reports, then make one fix pass (a reviewer once read a dependency-rule config and CODEOWNERS that the main session was still editing). When the tree is uncommitted, the reviewer prompts say so: use `git status` and `git diff`, and read untracked files.

| Round | Who | Model | Scope | Mode |
|---|---|---|---|---|
| 1 | architecture-reviewer ∥ security-reviewer ∥ code-reviewer — one message | sonnet · sonnet, effort **high** · sonnet | whole change: `$(git merge-base origin/<default> HEAD)..HEAD` | normal; pass the SPEC to security-reviewer (Untrusted inputs) |
| 1b | a second code-reviewer, fresh context, **only** the Step 2 item 7 adversarial pass (`Adversarial-pass-only mode`), effort **high** | sonnet, effort **high** | whole change, as round 1 | launched in the same message as round 1 for a group the plan marks `complex: yes`: it adds client-side cache or optimistic state, concurrency or retries, persisted time comparisons, a CLI that deletes data, or more than 25 changed files |
| ≥ 2 | only reviewers with `open` findings; **plus** security-reviewer when the delta touches a trust boundary (request handlers and routes, platform or auth code, adapters for external systems, prompt assembly for model calls, MCP or tool inputs) | haiku (all) | delta `<review-(n-1) commit>..HEAD` | **re-review**: prior findings list + delta |

Every group gets round 1, including infrastructure (IaC) and documentation groups; for documentation, the code-reviewer checks each factual statement against the code and measurements. Round 1b findings are numbered `C<n>` too and triaged like any other.

High effort only where a miss is most expensive: tracing new source → sink paths in round 1. Checking whether a known finding is closed is a narrow task — haiku.

Prompt for a re-review (architecture-reviewer / security-reviewer / code-reviewer):

```
Re-review mode. Delta: <from>..<to>. Prior findings:
- A3 | major | src/modules/x/service.ts:40 | no DB outside repository (onion-architecture §Step 3)
- S1 | ...
For each prior finding: resolved | open | regressed, with evidence. New findings only inside the delta.
```

code-reviewer gets the same re-review prompt (prior list = `C<n> | severity | file:line | problem`).

When the changed code is a detector or filter (a function that returns a verdict on untrusted text), the re-review prompt also lists the input classes of the spec row (prefix, suffix, separators, encodings) and asks **one** reviewer to run a cross-product probe in a scratch test outside the repo (or in the chunk's own test) and return every bypassing input class, not the first. Fixers run the same cross-product as a table test in the chunk. (SPEC-12 PR 2: four narrow-delta re-reviews found the bypasses of one IP-literal check one set at a time, hand-traced only.)

### 2. Triage (main session)

Number findings by reviewer: `A<n>` architecture, `S<n>` security, `C<n>` code-reviewer. Dedupe by `file:line + rule` (keep the higher severity, list both ids). Then one class per finding:

| Class | When | Action |
|---|---|---|
| `fix` | critical or major, blocking | fix this round |
| `fix-along` | minor / Nit in a file that already has a `fix` this round | fix in the same chunk — the file is open anyway |
| `defer` | any other minor / Nit | `Follow-ups` (PR body); never a round of its own. Not for a finding whose scenario ends in a console error or warning that the repository's e2e guard fails on (a duplicate React key): that is `fix` whatever severity the reviewer gave |
| `dispute` | a critical whose scenario depends on prior state ("existing rows", "used to be validated") | check the premise yourself first (grep every branch, `git cat-file -e <rev>:<path>`, and any insights files); refuted → downgrade and record why |
| `replan` | the fix changes a Test seam, a contract, or more than one module, or contradicts the plan | implementation-planner **fix plan addendum**, written to `~/.claude/plans/<plan-name>-addendum.md` (the planner can only write to the plan directory): a ready-to-append section between `=== APPEND BELOW ===` / `=== END APPEND ===` plus exact coverage-table row replacements → short user approval → the main session appends it to the archived plan, applies the replacements, deletes the draft and commits `SDD(<ID>): fix plan addendum` → its steps become the fix chunks (spec amendment first via spec-creator when an AC changes) |

`Unknown` → first the main session spends one `Grep` or `Read` on the reviewer's premise, as for `dispute` (SPEC-12 PR 1: "HEAD /api/search writes a log line" was refuted by the router's per-path method allow-list, which one `Grep` shows, after a fix-mode implementer had spent 6 turns and 0.23M tokens on it). A refuted premise is closed in the Review log with that evidence; the test is still written when it is cheap and pins the behavior. Otherwise `prove`: an implementer in fix mode writes the confirming test the reviewer named (≤ 30 lines: deferred promise, fake clock, viewport, fixture call) and runs it. Red → the Unknown becomes a finding and is fixed this round. Green → closed, with the test as evidence (keep the test). Only the user may accept an Unknown without a test; the Review log then records `accepted by user` and the reason. A non-blocking major with no clear fix and no Unknown → `defer`.

### 3. Fix

Group `fix` + `fix-along` by file into fix chunks (one module each). Per chunk an implementer in **fix mode** — `SendMessage` to the implementer that wrote the code if its context is still small, otherwise a fresh one. For UI code, the prompt names the e2e spec files the fix can affect and the repository's e2e command (with its port rules); the implementer runs them before returning, and no other agent uses the same port meanwhile (a review fix once passed every unit test and broke a racy e2e test that only the orchestrator's later full run caught). Prompt shape:

```
Fix mode. Plan: <path>. Red tests: <red_sha, test-first only> (never edit the test-writer's tests).
- A3 | src/modules/x/service.ts:40 | no DB outside repository | direction: move query to repository.ts
- C2 | ...
Fix only these. Report per id: fixed + evidence | can't — why.
```

Replan chunks run like normal plan chunks. After the chunks: commit `SDD(<ID>): review-<n>`.

### 4. Review log

Append to the archived plan (committed with the round):

```markdown
## Review log
| Round | Id | Reviewer | Severity | Class | Status | Commit |
|---|---|---|---|---|---|---|
| 1 | A3 | architecture | major | fix | resolved (r2) | abc1234 |
| 1 | C5 | code-reviewer | minor | defer | follow-up | — |
| 1 | C6 | code-reviewer | unknown | prove | resolved (green test) | def5678 |
```

## Exit and escalation

- **Exit:** no `open` / `regressed` blocking finding after a round's review → Phase 4 (Final).
- **Escalate to the user** (show the Review log and the open ids, ask how to proceed) when:
  - round 3 is done and blocking findings remain;
  - a finding oscillates — `resolved` in one round, `open`/`regressed` again later;
  - the implementer returns `can't` for the same id twice;
  - a reviewer and the implementer disagree twice on the same id (the reviewer re-flags what the implementer says is intended).
- **Finding class stop rule:** a finding class (same file, same function, same kind of input) that comes back as a new major after two fix passes stops the loop. The main session asks the owner once to choose (a) accept the residual, with a written list that is repeated in every later reviewer prompt as "owner-accepted, do not re-raise", or (b) redesign (an allowlist or a parser instead of a blacklist). (SPEC-12 PR 2: four re-review rounds, about 2.2M tokens, each returned the next member of one class, delimiters around an IP literal.)
- Never lower a severity or close a finding just to leave the loop; only the user's decision or a refuted premise (`dispute`) does that, and the Review log records why.
