#!/usr/bin/env bash
# State guard: never let a paper book silently restart from zero.
#   usage: state_guard.sh <cache-key-prefix> [artifact-name-prefix]
# - state cache found                        -> OK
# - no cache, book never existed (no backup) -> OK, first start of a new book
# - no cache, but backup artifacts exist     -> STOP: the state was lost
#   (a fresh state would be saved as "newest" and the prune step would then
#   delete the older history). Restore the cache from the newest artifact, or
#   to start from zero on purpose: Run workflow with allow_fresh_state = true.
set -euo pipefail
prefix="$1"; art="${2:-$1}"
caches=$(gh api "repos/$GITHUB_REPOSITORY/actions/caches?key=$prefix&per_page=100" \
  --jq "[.actions_caches[] | select(.key | test(\"^${prefix}[0-9]\"))] | length")
if [ "$caches" -gt 0 ]; then echo "State guard OK: $caches '${prefix}' cache(s) found"; exit 0; fi
backups=$(gh api "repos/$GITHUB_REPOSITORY/actions/artifacts?per_page=100" --paginate \
  --jq "[.artifacts[] | select(.name | test(\"^${art}[0-9]\"))] | length" | awk '{s+=$1} END {print s+0}')
if [ "$backups" -eq 0 ]; then
  echo "::notice::State guard: '${prefix}' has no cache and no backups - first start of this book"; exit 0
fi
if [ "${ALLOW_FRESH_STATE:-false}" = "true" ]; then
  echo "::warning::allow_fresh_state=true - '${prefix}' restarts from EMPTY state ($backups backup(s) exist)"; exit 0
fi
echo "::error::State guard: '${prefix}' cache is missing but $backups backup artifact(s) '${art}<run_id>' exist - stopping so the book is not reset. Restore the cache from the newest artifact (or run with allow_fresh_state=true to start from zero on purpose)."
exit 1
