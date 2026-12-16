#!/bin/bash
# Every check on the playbook itself, from anywhere. Run before a commit
# here; CI runs it on every push to main and every pull request.
set -eu
cd "$(dirname "$0")/.."
python3 tests/practice-length.py
echo "playbook checks: green"
