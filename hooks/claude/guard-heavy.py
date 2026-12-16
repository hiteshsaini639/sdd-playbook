#!/usr/bin/env python3
# Claude Code PreToolUse hook on Bash: refuses, before they run, the heavy
# commands that can fill the machine's memory and hang it. The practice:
# playbook/practices/machines.md -> Memory and network on a laptop, and
# playbook/practices/machine-checks.md. Installed by hooks/link.sh.
#
#   a test run, lint, type check or build not run through machine/capped
#     (jest, eslint, tsc, nest, ng, vitest, mvn, gradle; npm/pnpm/yarn test,
#     lint, build, check:*; a git commit in a repo whose husky hook runs them),
#     only on a machine that turned the ceiling on (machine/install.sh writes
#     ~/.config/sdd-playbook/memory-ceiling): elsewhere capped may not work
#   `npm run <script> -- --flag` where the script already passes --flag:
#     the tool then reads the flag twice (Jest takes `--maxWorkers='20%'
#     --maxWorkers=4` as 20 workers; the records app's 006/T1 hung the laptop so)
import json
import os
import re
import shlex
import sys

SEPARATORS = {';', ';;', '&', '&&', '|', '||', '|&', '(', ')', '\n'}
HEAVY_BINS = {'jest', 'eslint', 'tsc', 'nest', 'ng', 'vitest', 'mocha', 'playwright',
              'mvn', 'mvnw', 'gradle', 'gradlew', 'webpack', 'vite'}
HEAVY_SCRIPT = re.compile(r'^(test|lint|build|check|e2e|ci|verify|tsc|typecheck)([:_-]|$)')
SHELLS = {'bash', 'sh', 'zsh', 'dash'}
CEILING_ON = os.path.expanduser('~/.config/sdd-playbook/memory-ceiling')
CAPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.realpath(__file__)))), 'machine', 'capped')


def tokens(text):
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    return list(lex)


def all_tokens(command):
    try:
        return tokens(command.replace('\n', ' ; '))
    except ValueError:      # an unquoted heredoc or a stray quote: line by line
        out = []
        for line in command.splitlines():
            try:
                out += tokens(line) + [';']
            except ValueError:
                out += tokens(re.split(r'[\'"]', line, maxsplit=1)[0]) + [';']
        return out


def segments(toks):
    seg = []
    for t in toks:
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def base(word):
    return os.path.basename(word)


def strip_wrappers(words):
    """The command under env assignments and wrappers such as timeout or nice."""
    i = 0
    while i < len(words):
        w = words[i]
        b = base(w)
        if re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', w):
            i += 1
        elif b in ('env', 'nohup', 'command', 'exec', 'time', 'sudo', 'stdbuf', 'xargs'):
            i += 1
            while i < len(words) and (words[i].startswith('-') or
                                      (b == 'env' and '=' in words[i])):
                i += 2 if words[i] in ('-u', '-C', '-S') else 1
        elif b in ('nice', 'ionice'):
            i += 1
            while i < len(words) and words[i].startswith('-'):
                i += 2 if words[i] in ('-n', '-c', '-p') else 1
        elif b == 'timeout':
            i += 1
            while i < len(words) and words[i].startswith('-'):
                i += 2 if words[i] in ('-s', '-k', '--signal', '--kill-after') else 1
            i += 1      # the duration
        else:
            break
    return words[i:]


def package_scripts(folder):
    d = folder
    while True:
        p = os.path.join(d, 'package.json')
        if os.path.isfile(p):
            try:
                with open(p) as f:
                    return json.load(f).get('scripts') or {}
            except (OSError, ValueError):
                return {}
        up = os.path.dirname(d)
        if up == d:
            return {}
        d = up


def git_root(folder):
    d = folder
    while True:
        if os.path.exists(os.path.join(d, '.git')):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def npm_like(words, folder):
    """(is it heavy, script name, args after --, folder) for npm, pnpm or yarn."""
    tool = base(words[0])
    i = 1
    while i < len(words) and words[i].startswith('-') and words[i] != '--':
        if words[i] in ('--prefix', '-C', '--dir', '--cwd', '-w', '--workspace', '--filter'):
            if words[i] in ('--prefix', '-C', '--dir', '--cwd') and i + 1 < len(words):
                folder = os.path.join(folder, words[i + 1])
            i += 2
        else:
            i += 1
    if i >= len(words):
        return False, None, [], folder
    sub = words[i]
    rest = words[i + 1:]
    if sub in ('test', 't', 'tst'):
        script = 'test'
    elif sub in ('run', 'run-script', 'rum', 'urn'):
        script = rest[0] if rest else None
        rest = rest[1:]
    elif tool in ('pnpm', 'yarn') and not sub.startswith('-'):
        script = sub
    else:
        return False, None, [], folder
    after = rest[rest.index('--') + 1:] if '--' in rest else (rest if tool != 'npm' else [])
    heavy = bool(script and HEAVY_SCRIPT.match(script))
    return heavy, script, after, folder


def check(command, cwd, found):
    folder = cwd
    for seg in segments(all_tokens(command)):
        if base(seg[0]) in ('cd', 'pushd') and len(seg) > 1:
            folder = os.path.normpath(os.path.join(folder, os.path.expanduser(seg[1])))
            continue
        words = strip_wrappers(seg)
        if not words:
            continue
        capped = False
        if base(words[0]) == 'capped' or (base(words[0]) == 'systemd-run'
                                          and any('MemoryMax' in w for w in words)):
            capped = True
            words = words[1:]
            while words and words[0] in ('--cpus', '--max', '--'):
                words = words[1:] if words[0] == '--' else words[2:]
            words = strip_wrappers(words)
            if not words:
                continue
            if base(words[0]) == 'systemd-run':
                continue
        b = base(words[0])
        if b in SHELLS and '-c' in words[1:-1]:
            check(words[words.index('-c') + 1], folder, found)
            continue
        name = None
        if b in ('npm', 'pnpm', 'yarn'):
            heavy, script, after, pkg_folder = npm_like(words, folder)
            if script:
                body = package_scripts(pkg_folder).get(script, '')
                for a in after:
                    flag = a.split('=', 1)[0]
                    if flag.startswith('--') and re.search(re.escape(flag) + r'(?![\w-])', body):
                        found.append(
                            f'`{b} run {script} -- {a}`: the script already passes {flag} '
                            f'(`{body}`), so the tool reads it twice and may take the wrong one '
                            f'(Jest takes `--maxWorkers=\'20%\' --maxWorkers=4` as 20). '
                            f'Call the tool itself, `npx jest {a} …`, or leave the flag out.')
            if heavy:
                name = f'{b} {script}'
        elif b in ('npx', 'pnpx', 'bunx') or (b == 'pnpm' and words[1:2] == ['exec']):
            rest = [w for w in words[1:] if not w.startswith('-') and w != 'exec']
            if rest and base(rest[0]) in HEAVY_BINS:
                name = f'{b} {base(rest[0])}'
        elif b == 'node':
            if any(re.search(r'(^|/)(jest|eslint|tsc)(\.js)?$|jest/bin|eslint/bin', w)
                   for w in words[1:]):
                name = 'node <a test or lint tool>'
        elif b in HEAVY_BINS:
            name = b
        elif b == 'git':
            j, gfolder = 1, folder
            while j < len(words) and words[j].startswith('-'):
                if words[j] == '-C' and j + 1 < len(words):
                    gfolder = os.path.normpath(os.path.join(gfolder, words[j + 1]))
                    j += 2
                else:
                    j += 2 if words[j] in ('-c', '--git-dir', '--work-tree') else 1
            if j < len(words) and words[j] == 'commit':
                root = git_root(gfolder)
                if root and os.path.isfile(os.path.join(root, '.husky', 'pre-commit')):
                    name = 'git commit (its husky hook runs lint and tests)'
        if name and not capped and os.path.exists(CEILING_ON):
            head = words[:words.index('--')] if '--' in words else words
            how = (f'`{CAPPED} --cpus 5 git commit …`' if name.startswith('git commit')
                   else f'`{CAPPED} {" ".join(head[:3])} …`')
            found.append(f'{name} runs with no memory ceiling. Run it as {how}.')


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if event.get('tool_name') != 'Bash':
        return 0
    command = (event.get('tool_input') or {}).get('command') or ''
    cwd = event.get('cwd') or os.getcwd()
    found = []
    try:
        check(command, cwd, found)
    except Exception:       # a guard that cannot read a command lets it pass
        return 0
    if not found:
        return 0
    print('Refused by the playbook\'s heavy-run guard (playbook/practices/machines.md'
          ' -> Memory and network on a laptop): a heavy run with too many workers'
          ' hung a laptop for 30 minutes (the records app, 006/T1, 2026-12-16).', file=sys.stderr)
    for f in dict.fromkeys(found):
        print(f'  - {f}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
