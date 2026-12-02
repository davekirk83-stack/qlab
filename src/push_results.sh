#!/usr/bin/env bash
# Push a runner's results commit without ever losing it (2 Dec 2026).
# Usage: bash src/push_results.sh <results dir> <rescue-branch prefix>
# Why: the 06:01-11:42 LIVE session of 2 Dec could not push. Main had wiped runs/ig_live/hist_cache (ee5f29d) while the
# session updated those files; `git rebase -X theirs` does not settle a modify/delete conflict, the step failed and the
# session's bars, logs and state never reached the repo. Now: retry, settle conflicts with the session's own copy of its
# results dir, and if all else fails push the commit to a rescue branch so nothing is lost.
DIR="$1"; NAME="${2:-runner}"
for i in 1 2 3 4 5 6; do
  git push -q origin HEAD:main && { echo "results pushed"; exit 0; }
  git fetch -q origin main
  if ! git rebase -q -X theirs origin/main; then
    echo "rebase conflict - keeping this session's copy of $DIR"
    git diff --name-only --diff-filter=U
    git add -A "$DIR" && GIT_EDITOR=true git rebase --continue || git rebase --abort
  fi
  echo "push retry $i"; sleep $((i*7))
done
B="rescue/$NAME-$(date -u +%Y%m%dT%H%M)"
git push -q origin "HEAD:refs/heads/$B" && echo "::warning::could not push to main - results saved on branch $B"
exit 1
