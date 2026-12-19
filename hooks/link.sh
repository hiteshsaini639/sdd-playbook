#!/bin/bash
# Installs the playbook's hooks in a project. Run from the spec repo's root
# (or a single repo's), with the playbook at playbook/. The practice:
# playbook/practices/machine-checks.md.
#
#   playbook/hooks/link.sh spec <product folder>...   a spec repo and its product repos
#   playbook/hooks/link.sh single <code folder>...    one repo holding specs and code
#
# Each repo gets the commit-msg hook, linked, and its role in its git
# config; git does not version either. The project gets, in
# .claude/settings.json (commit it), the Claude Code guard and a session
# start that runs this again with --session, so a fresh clone (a cloud
# session, another machine) links itself when Claude Code starts in it.
# --session prints only what changed or is wrong, skips product folders
# not cloned here, and leaves settings.json alone. A commit-msg hook a
# repo already has is left alone and reported. Safe to run again.
set -eu
[ -d playbook/hooks ] || { echo "run from the spec repo root (no playbook/hooks here)"; exit 2; }
session=
[ "${1:-}" = --session ] && { session=1; shift; }
mode="${1:-}"
[ $# -gt 0 ] && shift
hook="$(pwd)/playbook/hooks/git/commit-msg"

say() { [ -n "$session" ] || echo "$1"; }

link_hook() {  # <repo folder> <role>
  local hooks target top chain
  if ! git -C "$1" rev-parse --git-dir >/dev/null 2>&1; then
    say "not a git repo, skipped: $1"
    return
  fi
  hooks="$(git -C "$1" rev-parse --path-format=absolute --git-path hooks)"
  target="$hooks/commit-msg"
  top="$(git -C "$1" rev-parse --show-toplevel)"
  # The line a hook of the repo's own runs the playbook's check by: a path
  # from the repo to the playbook, the same on every machine, and nothing
  # done where the playbook is not cloned beside it (CI checks there).
  chain="hook=\"\$(git rev-parse --show-toplevel)/$(python3 -c 'import os,sys; print(os.path.relpath(*sys.argv[1:]))' "$hook" "$top")\"; if [ -x \"\$hook\" ]; then \"\$hook\" \"\$1\"; fi"
  # A hooks folder in the work tree (husky's core.hooksPath=.husky) is
  # versioned: a link there is one machine's path in the team's repo.
  case "$hooks/" in
    "$(git -C "$1" rev-parse --path-format=absolute --git-common-dir)"/*) ;;
    "$top"/*)
      if grep -qs 'playbook/hooks/git/commit-msg' "$target"; then
        say "chained already, from the repo's own hooks folder: $1"
      else
        echo "kept, the repo's own hooks folder in its work tree: $1 ($hooks, core.hooksPath). The playbook's commit check runs there once its commit-msg, which the repo versions, calls it. Add this line to $target through the repo's own spec: $chain"
      fi
      git -C "$1" config sdd.role "$2"
      return ;;
  esac
  mkdir -p "$hooks"
  if [ -L "$target" ] && [ -e "$target" ] && [[ "$(readlink "$target")" == */playbook/hooks/git/commit-msg ]]; then
    say "linked already: $1"
  elif [ -L "$target" ] && [[ "$(readlink "$target")" == */playbook/hooks/git/commit-msg ]]; then
    ln -sf "$hook" "$target"    # a link into a clone that has moved or gone
    echo "commit check relinked: $1"
  elif grep -qs 'playbook/hooks/git/commit-msg' "$target"; then
    say "chained already, from the repo's own commit-msg hook: $1"
  elif [ -e "$target" ] || [ -L "$target" ]; then
    echo "kept, the repo's own commit-msg hook: $1 ($target). The playbook's commit check runs there once that hook calls it. Add this line to it: $chain"
  else
    ln -s "$hook" "$target"
    echo "commit check linked: $1"
  fi
  git -C "$1" config sdd.role "$2"
}

# The pin: a commit on no remote is one no other clone can check out, and a
# pin behind main lacks its lessons (practices/multi-repo-sdd.md → Keeping
# the playbook current). "Behind" reads the last fetch, refreshed in the
# background at most twice a day, so a session start never waits on it.
# playbook/ as its own clone, a submodule's included. A plain copy of the
# folder is not one: git -C there reaches the spec repo, whose remote and
# hooks are not the playbook's (tests/hooks.test.py).
playbook_is_repo() {
  [ "$(git -C playbook rev-parse --show-toplevel 2>/dev/null)" = "$(cd playbook && pwd -P)" ]
}

check_pin() {
  local head fetched behind
  playbook_is_repo || return 0
  git -C playbook remote get-url origin >/dev/null 2>&1 || return 0
  head="$(git -C playbook rev-parse HEAD 2>/dev/null)" || return 0
  if [ -z "$(git -C playbook branch -r --contains "$head" 2>/dev/null || true)" ]; then
    echo "playbook/ is at ${head:0:7}, which is on no remote branch, so no other clone can check it out: push it before committing the pin (playbook/practices/multi-repo-sdd.md → Keeping the playbook current)"
  fi
  if git -C playbook rev-parse --verify -q origin/main >/dev/null; then
    behind="$(git -C playbook rev-list --count "$head..origin/main" 2>/dev/null || echo 0)"
    if [ "$behind" -gt 0 ]; then
      echo "playbook/ is $behind commits behind the playbook's main: playbook/machine/sync-projects moves every project's pin (playbook/practices/multi-repo-sdd.md → Keeping the playbook current)"
    fi
  fi
  fetched="$(git -C playbook rev-parse --path-format=absolute --git-path FETCH_HEAD 2>/dev/null)" || return 0
  if [ ! -e "$fetched" ] || [ -n "$(find "$fetched" -mmin +720 2>/dev/null)" ]; then
    (GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10" \
      timeout 60 git -C playbook fetch -q origin >/dev/null 2>&1 &)
  fi
  return 0
}

# A lesson is committed in playbook/ itself: the playbook's own checks run
# there, tests/run.sh before each commit (each file's length, no private
# word) and tests/private-words.py on its message. A hook playbook/ already
# has is left alone.
link_playbook_checks() {
  local hooks hook script
  playbook_is_repo || return 0
  hooks="$(git -C playbook rev-parse --path-format=absolute --git-path hooks 2>/dev/null)" || return 0
  for pair in pre-commit:run.sh commit-msg:private-words.py; do
    hook="${pair%%:*}" script="${pair#*:}"
    [ -x "playbook/tests/$script" ] || continue
    if [ -e "$hooks/$hook" ] || [ -L "$hooks/$hook" ]; then
      continue
    fi
    mkdir -p "$hooks"
    ln -s "$(pwd)/playbook/tests/$script" "$hooks/$hook"
    echo "playbook check linked: tests/$script runs as $hook in playbook/"
  done
  return 0
}

# A lesson on a branch of the playbook, here or in its own checkout on this
# machine (machine/unmerged-lessons), is said at every session start until
# main holds it on GitHub.
check_lessons() {
  local lessons
  [ -x playbook/machine/unmerged-lessons ] || return 0
  lessons="$(playbook/machine/unmerged-lessons "$(pwd)/playbook" 2>/dev/null)" && return 0
  [ -n "$lessons" ] || return 0
  echo "lessons not in the playbook's main on GitHub: merge each into main the day it is written, then push (playbook/practices/multi-repo-sdd.md → Keeping the playbook current):"
  printf '%s\n' "$lessons" | sed 's/^/  /'
  return 0
}

check_pin
check_lessons
link_playbook_checks

case "$mode" in
  spec)
    link_hook . spec
    for repo in "$@"; do link_hook "$repo" product; done ;;
  single)
    link_hook . single
    git config sdd.codePaths "$*"
    [ $# -gt 0 ] || say "no code folders named: code commits are not checked for a task" ;;
  *)
    echo "usage: playbook/hooks/link.sh [--session] spec <product folder>... | single <code folder>..."
    exit 2 ;;
esac

[ -n "$session" ] && exit 0

python3 - "$mode" "$@" <<'PY'
import json, os, shlex, sys
path = '.claude/settings.json'
guards = ['"$CLAUDE_PROJECT_DIR"/playbook/hooks/claude/guard-git.py',
          '"$CLAUDE_PROJECT_DIR"/playbook/hooks/claude/guard-heavy.py']
# Self-contained, because in a fresh clone playbook/ may still be empty.
link = 'playbook/hooks/link.sh --session ' + ' '.join(shlex.quote(a) for a in sys.argv[1:])
start = ('cd "$CLAUDE_PROJECT_DIR" && '
         '{ [ -x playbook/hooks/link.sh ] || GIT_TERMINAL_PROMPT=0 git submodule update --init playbook >/dev/null 2>&1; }; '
         f'if [ -x playbook/hooks/link.sh ]; then {link}; '
         'else echo "playbook/ is empty and could not be fetched: the playbook skills, '
         'the git guard and the commit check are off in this session"; fi')
data = {}
if os.path.exists(path):
    with open(path) as f:
        data = json.load(f)
hooks = data.setdefault('hooks', {})
changed = []

pre = hooks.setdefault('PreToolUse', [])
for guard in guards:
    if not any(h.get('command') == guard for e in pre for h in e.get('hooks', [])):
        pre.append({'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': guard}]})
        changed.append('the ' + guard.rsplit('/', 1)[1])

ours = lambda h: 'playbook/hooks/link.sh --session' in h.get('command', '')
ss = hooks.setdefault('SessionStart', [])
if not any(h.get('command') == start for e in ss for h in e.get('hooks', [])):
    for e in ss:
        e['hooks'] = [h for h in e.get('hooks', []) if not ours(h)]
    ss[:] = [e for e in ss if e['hooks']]
    ss.append({'hooks': [{'type': 'command', 'command': start, 'timeout': 60}]})
    changed.append('the session start')

if changed:
    os.makedirs('.claude', exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    print(f'{" and ".join(changed)} added to .claude/settings.json: commit it')
else:
    print('guard and session start in .claude/settings.json already')
PY
