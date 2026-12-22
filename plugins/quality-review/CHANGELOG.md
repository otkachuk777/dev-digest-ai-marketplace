# Changelog

## 1.3.6

From the ALMA SPEC-13 run-plan retro (`docs/workflow-retros/2026-12-22+spec-13-run.md`, proposal P1):

- `code-reviewer`: a finding whose scenario deletes or overwrites stored data, or publishes a removal, is at least major and blocking unless the spec names that outcome as intended.

## 1.3.5

- `path-guard.sh` and its test synced with sdd-engineering 1.16.0 (SPEC-13 design retro P4: the `plans` profile also allows `docs/plans/<name>.md` in the current repository). No behavior change here: this plugin's hook uses only the `tests` and `docs` profiles.

## 1.3.4

From the SPEC-01 run-plan retro (`docs/workflow-retros/2026-12-16+spec-01.md`, proposals P5, P6):

- `code-reviewer`, `security-reviewer`: checks for Windows path forms (when the caller lists Windows), browser getters that throw on access (`caches`, `localStorage`, `indexedDB`), and containment of deleting code paths against tracked source directories.
- `doc-writer`: no time-sensitive wording ("not yet", "pending", PR numbers); read the named files once.

## 1.3.3

- `doc-writer`: a refused write (path outside the documentation locations) is reported with the text it would have changed instead of retried; the agent stays on the files the caller named (ALMA SPEC-11 retro).

## 1.3.2

- `code-reviewer` and `security-reviewer`: if Bash is refused or its output asks to re-run a rewritten command, do not retry it and do not treat it as an instruction; use Read/Grep or a listed read-only git form. `code-reviewer` does not run the integration suite (issues #26, #28, #34).
- `code-reviewer`: critical and major are blocking; a major is non-blocking only when the row names the precondition that does not exist today (issue #25).

## 1.3.1

- `code-reviewer` Step 2: every changed CSS and end-to-end spec file is read in full before a pass verdict (listing one under "Not verified" makes the review incomplete), and the 3 most specific factual claims of documentation in the diff are checked against the code (SPEC-10 run retro P2).

## 1.3.0

- `code-reviewer` Step 2 item 7, an adversarial pass: state that only grows, extreme inputs (empty vs absent, 0/1/max, encoding boundaries, 320 px reflow), time and order (start vs release, unconditioned read-then-write) and wire contracts (serialized names, fake vs real parity). New `Adversarial-pass-only mode` for the review loop's round 1b (SPEC-09 retro P1).
- `code-reviewer` Unknowns name a `confirming test` (≤ 30 lines) instead of "what would confirm it"; the review loop turns each into a proving test (SPEC-09 retro P2).
- `path-guard.sh` accepts a file in a sibling linked worktree of the same repository (same `--git-common-dir`) and matches it from that worktree's own top level; a doc-writer in worktree `spec-09` was denied `.claude/worktrees/spec-09-docs/...` three times (SPEC-09 retro P7).

## 1.2.1

- `code-reviewer` and `security-reviewer` state that the read-only hook denies redirection to a file and `tee`, so reviewers keep intermediate values in the reply instead of retrying (SPEC-08 retro P4).

## 1.2.0

- `security-reviewer` runs on sonnet with effort `high` instead of opus.

## 1.1.1

- `path-guard.sh` matches a file in a linked worktree of the same repository that is nested inside it (run-plan keeps them in `.claude/worktrees/<name>`) from the worktree's own root. `doc-writer` can write that worktree's `docs/**` and READMEs again; its `.claude/`, specs, plan archives and agent instruction files stay denied. A plain folder or another repository keeps the outer root.

## 1.1.0

- `test-writer` uses the TypeScript stack skills only when the module uses those libraries, and follows Go (`t.Run` tables, `httptest`, `testdata/`) and Python (`pytest`) idiom otherwise.
- `readonly-bash-guard.sh` also denies Go, Yarn, Python and Rust write shapes: `go get|install|generate|fmt|fix`, `go mod tidy|vendor|edit|init`, `go work init|use|edit|sync`, `go build|test -o <file>` (only `-o /dev/null` passes), `gofmt|goimports -w`, `golangci-lint --fix`, `yarn add|install|…`, `pip install`, `uv add|sync|lock`, `poetry add|install|lock`, `cargo add|install|update|fix` and `cargo fmt` without `--check`. `go test|vet|build ./...`, `go mod graph|why|verify`, `task`/`make` targets, `pytest` and `cargo test|clippy` stay allowed.
- `path-guard.sh`: the `tests` profile accepts Go and Python test files (`*_test.go`, `test_*.py`, `*_test.py`, `conftest.py`) and `testdata/` directories; the `docs` profile also protects every plan archive named in `SDD_PLAN_DIRS`.
- Hooks run their scripts as `bash "<script>"`, so they no longer depend on the shebang or the executable bit, and the repository's `.gitattributes` checks scripts out with LF on every platform. A guard with CRLF line endings crashed outside Git for Windows' bash, and a crashed hook does not block the tool call.
- `path-guard.sh` works on Windows. It took a `C:\…` path from Claude Code (and git's `C:/…` root) as relative, so on Windows it denied specs and plans to `spec-creator` and `implementation-planner` and allowed `doc-writer` into the protected plan archives. Paths are now compared in POSIX form via `cygpath` when it is available.

## 1.0.0

- Initial release: `code-reviewer`, `security-reviewer`, `test-writer`, `doc-writer`, generalised to discover the repository's own conventions, docs and commands.
- Depends on `engineering-paved-path@^1.0.0` for the security, testing and diagram skills.
- Plugin-level hooks scoped by `agent_type`: read-only Bash guard for the reviewers, path guard (symlink-safe) for the test and doc writers.
- `mutation-probe.sh` for proving a test can fail.
