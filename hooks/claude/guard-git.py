#!/usr/bin/env python3
# Claude Code PreToolUse hook on Bash: refuses, before they run, the git
# commands the playbook forbids an agent. The practice:
# playbook/practices/machine-checks.md. Installed by hooks/link.sh.
#
#   git add -A, --all, -u, --update, or `.` `:/` `*`   sweeps up work that is
#   git commit -a, --all                               not this task's
#   --no-verify on any git command, git commit -n      skips the commit-msg check
#   git commit --amend, unless the same command first   rewrites whatever HEAD is,
#     checks HEAD is the commit meant:                   another session's commit
#     [ "$(git rev-parse HEAD)" = <sha> ] && git commit --amend …    included
#
# It also refuses one command that is not git's: a wait loop (`while`,
# `until`) over `pgrep -f` or `pkill -f`. Its pattern is in the loop's own
# shell's command line, so it always matches and the loop never ends.
# (the health app: children left such loops running on 7 Dec 2026; the rule went
# into the feature loop's child prompt; 068/T6's child wrote one again on
# 9 Dec, so it became this check, machine-checks.md → A rule broken twice.)
# The amend: side-sessions.md forbade it after an amend rewrote the 005
# session's tick (the records app, 16 Dec 2026); a session amended three
# times on shared mains on 18 Dec, its own commits by luck, so it became this.
import json
import re
import shlex
import sys

SEPARATORS = {';', ';;', '&', '&&', '|', '||', '|&', '(', ')'}
GLOBAL_VALUE = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--config-env'}
SWEEP_PATHS = {'.', './', ':/', ':/:', '*', ':(top)'}
COMMIT_VALUE = set('mFCct')     # the next token, or the rest of the cluster, is a value
COMMIT_ATTACHED = set('Su')     # an optional value attached to the flag

STAGE_BY_PATH = 'stage by path: `git add <the files this task changed>`'


def tokens(text):
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    return list(lex)


def all_tokens(command):
    try:
        return tokens(command)
    except ValueError:      # an unquoted heredoc or a stray quote: line by line
        out = []
        for line in command.splitlines():
            try:
                out += tokens(line) + [';']
            except ValueError:
                out += tokens(re.split(r'[\'"]', line, maxsplit=1)[0]) + [';']
        return out


def git_commands(toks):
    """Each `git …` in the token list, as (subcommand, args)."""
    for i, t in enumerate(toks):
        if t != 'git' and not t.endswith('/git'):
            continue
        j = i + 1
        while j < len(toks) and toks[j].startswith('-') and toks[j] not in SEPARATORS:
            j += 2 if toks[j] in GLOBAL_VALUE else 1
        if j >= len(toks) or toks[j] in SEPARATORS:
            continue
        args = []
        for t2 in toks[j + 1:]:
            if t2 in SEPARATORS or t2 == 'git':
                break
            args.append(t2)
        yield toks[j], args


def refusals(sub, args):
    out = []
    if '--no-verify' in args:
        out.append(f'`git {sub} --no-verify` skips the commit-msg check. '
                   'If the check is wrong, say so; it is fixed in the playbook')
    if sub == 'add':
        after_dashes = False
        for a in args:
            if a == '--':
                after_dashes = True
            elif not after_dashes and a in ('--all', '--update'):
                out.append(f'`git add {a}` sweeps up work that is not this task\'s; {STAGE_BY_PATH}')
            elif not after_dashes and re.fullmatch(r'-[^-]+', a) and set(a[1:]) & set('Au'):
                out.append(f'`git add {a}` sweeps up work that is not this task\'s; {STAGE_BY_PATH}')
            elif (after_dashes or not a.startswith('-')) and a in SWEEP_PATHS:
                out.append(f'`git add {a}` stages everything under it; {STAGE_BY_PATH}')
    if sub == 'commit':
        skip_next = False
        for a in args:
            if skip_next:
                skip_next = False
                continue
            if a == '--all':
                out.append(f'`git commit --all` commits every changed file; {STAGE_BY_PATH}, then commit')
            elif re.fullmatch(r'-[^-]+', a):
                for k, ch in enumerate(a[1:]):
                    if ch == 'a':
                        out.append(f'`git commit {a}` commits every changed file; {STAGE_BY_PATH}, then commit')
                    elif ch == 'n':
                        out.append(f'`git commit {a}` skips the commit-msg check')
                    elif ch in COMMIT_VALUE:
                        skip_next = k == len(a) - 2
                        break
                    elif ch in COMMIT_ATTACHED:
                        break
            elif a in ('--message', '--file', '--reuse-message', '--reedit-message',
                       '--template', '--author', '--date', '--fixup', '--squash'):
                skip_next = True
    return out


HEREDOC = re.compile(r'<<-?\s*([\'"]?)([A-Za-z_][A-Za-z0-9_]*)\1')
SINGLE_QUOTED = re.compile(r"'[^']*'")
# -f anywhere among the options: `pkill -0 -f jest` and `pgrep -u me -f x`
# match their own shell as surely as `pgrep -f x` (tests/hooks.test.py).
SELF_MATCHING_LOOP = re.compile(
    r'\b(while|until)\b.*?\b(pgrep|pkill)\b[^;\n|&]*?\s(-[A-Za-z0-9]*f[A-Za-z0-9]*|--full)\b'
    r'.*?\bdone\b', re.S)


def code_only(command):
    """The command without what a shell never runs: heredoc bodies and
    single-quoted text (a doc or a script being written, a commit message)."""
    lines, out, end = command.split('\n'), [], None
    for line in lines:
        if end is not None:
            if line.strip() == end:
                end = None
            continue
        m = HEREDOC.search(line)
        if m:
            end = m.group(2)
        out.append(line)
    return SINGLE_QUOTED.sub("''", '\n'.join(out))


def wait_loop_refusals(command):
    if SELF_MATCHING_LOOP.search(code_only(command)):
        return ['a wait loop over `pgrep -f` or `pkill -f` matches its own shell, whose command '
                'line holds the pattern, so it never ends. Wait on the process id instead: '
                '`kill -0 <pid>` in short foreground checks (or the harness\'s own wait for a '
                'background task), as the feature loop\'s child prompt says']
    return []


AMEND_NAMED = re.compile(
    r'(rev-parse\b[^;&|\n]*\bHEAD\b[^;&|\n]*=\s*["\']?[0-9a-f]{7,40}\b'
    r'|\b[0-9a-f]{7,40}["\']?\s*=\s*["\']?\$\(git\b[^;&|\n]*\brev-parse\b[^;&|\n]*\bHEAD\b)'
    r'[^;|\n]*?&&[^;|\n]*?\bcommit\b[^;|\n]*?--amend\b')
AMEND = ('`git commit --amend` rewrites whatever commit HEAD is, and in a shared checkout '
         'another session may have committed since yours. Fix yours with a new commit; in a '
         'checkout only you use, name the commit first: '
         '`[ "$(git rev-parse HEAD)" = <sha> ] && git commit --amend …` '
         '(practices/side-sessions.md)')


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if event.get('tool_name') != 'Bash':
        return 0
    command = (event.get('tool_input') or {}).get('command') or ''
    found = wait_loop_refusals(command)
    if 'git' in command:
        for sub, args in git_commands(all_tokens(command)):
            found += refusals(sub, args)
            if sub == 'commit' and '--amend' in args and not AMEND_NAMED.search(command):
                found.append(AMEND)
    if not found:
        return 0
    print('Refused by the playbook\'s Bash guard (playbook/practices/machine-checks.md):',
          file=sys.stderr)
    for f in dict.fromkeys(found):
        print(f'  - {f}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
