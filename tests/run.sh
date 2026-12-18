#!/bin/bash
# Every check on the playbook itself, from anywhere. Run before a commit
# here: hooks/link.sh makes it the pre-commit hook of a project's playbook/,
# and CI runs it on every push to main and every pull request.
# As a hook it checks the tree being committed, a worktree's included,
# not the clone its link points into.
set -eu
root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$root" ] || [ ! -f "$root/tests/practice-length.py" ]; then
  root="$(dirname "$(readlink -f "$0")")/.."
fi
cd "$root"
python3 tests/practice-length.py
python3 tests/private-words.py
python3 tests/hooks.test.py
python3 tests/sync-projects.test.py
echo "playbook checks: green"
