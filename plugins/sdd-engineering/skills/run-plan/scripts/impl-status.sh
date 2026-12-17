#!/usr/bin/env bash
# Read-only: where is a feature in the run-plan workflow? Derived from artifacts only — the SPEC's Status,
# the approved plan (given path, or an archived plan in docs/plans/ or docs/cc-plans/ whose `- Source:` line is the spec;
# override the directories with SDD_PLAN_DIRS="dir1 dir2")
# and the last `SDD(SPEC-NN): <phase>` (or `SDD(TECH-NN): <phase>`) commit.
# A technical plan has no spec: its id is TECH-NN on the `- Source:` line, and `- Plan status: implemented` in the
# plan takes the place of the spec's `Status: implemented`.
# Usage: impl-status.sh <SPEC-NN | TECH-NN | path/to/plan.md>   (run inside the repo / worktree)
# Prints one line: phase=<blocked-spec|blocked-plan|setup|build|review|final|done> spec=<path|none>
#                  status=<…|technical> plan=<path|none> last=<phase marker|none> review_round=<next round, 0 = not started>
set -uo pipefail
ARG=${1:?usage: impl-status.sh <SPEC-NN | TECH-NN | plan path>}
cd "$(git rev-parse --show-toplevel)" || exit 1

PLAN=none
if [ -f "$ARG" ]; then
  PLAN=$ARG
  ID=$(grep -m1 -E '^- Source: ' "$ARG" | grep -oE '(SPEC|TECH)-[0-9]+' | head -1)
else
  ID=$(printf '%s' "$ARG" | grep -oE '(SPEC|TECH)-[0-9]+' | head -1)
fi
[ -n "${ID:-}" ] || { echo "error: no SPEC-NN or TECH-NN in '$ARG' (a plan needs a '- Source:' line naming SPEC-NN-<slug> or TECH-NN)" >&2; exit 64; }

SPEC=none STATUS=none
[[ "$ID" == TECH-* ]] && STATUS=technical
for d in specs */specs; do
  [ "$STATUS" = technical ] && break
  [ -d "$d" ] || continue
  f=$(grep -lE "^Spec ID: $ID\$" "$d"/SPEC-*.md 2>/dev/null | head -1)
  [ -n "$f" ] && { SPEC=$f; break; }
done
[ "$SPEC" != none ] && STATUS=$(sed -nE 's/^Status: *([a-z]+).*/\1/p' "$SPEC" | head -1)

# The planner template names its spec on a `- Source:` line; a mere mention elsewhere does not count.
if [ "$PLAN" = none ]; then
  # A `- Source:` line may name another id as a mere reference ("TECH-12 ... follow-up to SPEC-11"). Prefer the plans
  # whose FIRST id on the Source line is ours; fall back to any plan that names it.
  for d in ${SDD_PLAN_DIRS:-docs/plans docs/cc-plans}; do
    ANY=$(grep -lE "^- Source: .*$ID([^0-9]|\$)" "$d"/*.md 2>/dev/null)
    [ -n "$ANY" ] || continue
    OWN=$(for f in $ANY; do
      [ "$(grep -m1 -E '^- Source: ' "$f" | grep -oE '(SPEC|TECH)-[0-9]+' | head -1)" = "$ID" ] && echo "$f"
    done)
    PICK=${OWN:-$ANY}
    PLAN=$(printf '%s\n' "$PICK" | tail -1)
    [ "$(printf '%s\n' "$PICK" | wc -l)" -gt 1 ] && echo "note: several plans name $ID, using the newest by file name: $(printf '%s' "$PICK" | tr '\n' ' ')" >&2
    break
  done
  [ -n "$PLAN" ] || PLAN=none
fi

LAST=$(git log --format=%s --grep="^SDD($ID): " -1 | sed -E "s/^SDD\\($ID\\): *//")
[ -n "$LAST" ] || LAST=none
ROUND=0
case "$LAST" in review-*) ROUND=$(( ${LAST#review-} + 1 ));; esac

[ "$STATUS" = technical ] && [ "$PLAN" != none ] && grep -qE '^- Plan status: implemented' "$PLAN" && STATUS=implemented

# An amendment plan (`- Source:` names an "Amendment") re-opens an implemented spec: treat the spec as approved, so a
# fresh session starts the amendment (setup, then build/review by its markers) instead of reporting "done".
AMEND=0
[ "$PLAN" != none ] && grep -m1 -E '^- Source: ' "$PLAN" | grep -qi 'amendment' && AMEND=1
[ "$STATUS" = implemented ] && [ "$AMEND" = 1 ] && [ "$LAST" != none ] && STATUS=approved

if [ "$STATUS" = implemented ] && [ "$AMEND" = 1 ]; then
  PHASE=setup      # amendment not started: no SDD markers yet
elif [ "$STATUS" = implemented ]; then
  # Squash at G3 removes the markers; an implemented spec is either at Final (PR not opened) or done.
  case "$LAST" in none) PHASE=done;; *) PHASE=final;; esac
elif [ "$STATUS" != approved ] && [ "$STATUS" != technical ]; then PHASE=blocked-spec   # run spec-creator, get it approved
elif [ "$PLAN" = none ]; then PHASE=blocked-plan            # run implementation-planner, approve the plan
else
  case "$LAST" in
    none) PHASE=setup;;
    gate) PHASE=review; ROUND=1;;
    review-*) PHASE=review;;
    *) PHASE=build;;                                          # plan, skeleton, red-tests, chunk-<k>
  esac
fi
echo "phase=$PHASE spec=$SPEC status=$STATUS plan=$PLAN last=$LAST review_round=$ROUND"
