#!/bin/bash
# Every check on the playbook itself, from anywhere. Run before a commit
# here: hooks/link.sh makes it the pre-commit hook of a project's playbook/,
# and CI runs it on every push to main and every pull request.
set -eu
cd "$(dirname "$(readlink -f "$0")")/.."
python3 tests/practice-length.py
python3 tests/private-words.py
echo "playbook checks: green"
