#!/usr/bin/env python3
# The hooks every session and every commit passes through, held to what
# they must refuse and what they must let by. The practice:
# practices/machine-checks.md. A case per rule, and the command that taught
# it where there was one. Run by tests/run.sh, so CI runs it on each push.
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

# Run as a pre-commit hook, this inherits the variables by which git tells
# a hook where its repo is (GIT_DIR, GIT_INDEX_FILE, ...). Left set, every
# `git init` and `git add` below lands in that repo: from a linked worktree
# they marked the playbook's checkout bare and staged src/a.ts in another
# session's index (16 Dec 2026). They go before any git runs.
LOCAL_ENV = subprocess.run(['git', 'rev-parse', '--local-env-vars'],
                           capture_output=True, text=True).stdout.split()
for name in LOCAL_ENV:
    os.environ.pop(name, None)

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUARD_GIT = ROOT / 'hooks/claude/guard-git.py'
GUARD_HEAVY = ROOT / 'hooks/claude/guard-heavy.py'
COMMIT_MSG = ROOT / 'hooks/git/commit-msg'
failures = []
cases = 0


def expect(what, got, want):
    global cases
    cases += 1
    if got != want:
        failures.append(f'{what}: exit {got}, wanted {want}')


def guard(path, command, cwd, home):
    event = {'tool_name': 'Bash', 'tool_input': {'command': command}, 'cwd': str(cwd)}
    env = dict(os.environ, HOME=str(home))
    return subprocess.run([sys.executable, str(path)], input=json.dumps(event), text=True,
                          capture_output=True, env=env).returncode


REFUSE, PASS = 2, 0

GIT_CASES = [
    ('git add -A', REFUSE),
    ('git add --all', REFUSE),
    ('git add -u', REFUSE),
    ('git add .', REFUSE),
    ('git add -- .', REFUSE),
    ('git add :/', REFUSE),
    ('git -C backend add -A', REFUSE),
    ('cd backend && git add . && git commit -m x', REFUSE),
    ('git commit -a -m x', REFUSE),
    ('git commit -am "x"', REFUSE),
    ('git commit --all -m x', REFUSE),
    ('git commit -n -m x', REFUSE),
    # an amend rewrites whatever HEAD is: it names the commit it means first
    ('git commit --amend --no-edit', REFUSE),
    ('git -C x commit -q --amend -m y -- playbook', REFUSE),
    ('[ "$(git rev-parse HEAD)" = 3050512 ] ; git commit --amend --no-edit', REFUSE),
    ('[ "$(git rev-parse HEAD)" = 3050512 ] || git commit --amend --no-edit', REFUSE),
    ('[ "$(git rev-parse HEAD)" = 3050512 ] && git commit --amend --no-edit', PASS),
    ('test "$(git -C x rev-parse --short HEAD)" = abc1234 && git -C x add f && git -C x commit -q --amend -m y', PASS),
    ('[ abc1234 = "$(git rev-parse --short HEAD)" ] && git commit --amend --no-edit', PASS),
    ('git commit -m "no --amend here"', PASS),
    ('git commit --no-verify -m x', REFUSE),
    ('git push --no-verify origin main', REFUSE),
    ('git add src/a.ts specs/012-x/tasks.md', PASS),
    ('git add -p src/a.ts', PASS),
    ('git commit -m "fix: the -a flag in the docs"', PASS),
    ('git commit -m x -- src/a.ts', PASS),
    ('git commit -F msg.txt', PASS),
    ('git status --short && git log --oneline -3', PASS),
    ('echo "never git add -A here"', PASS),
    # the wait loop over pgrep -f matches its own shell (068/T6, 9 Dec 2026)
    ('while pgrep -f "npm test" >/dev/null; do sleep 5; done', REFUSE),
    ('until ! pkill -0 -f jest; do sleep 2; done', REFUSE),
    ('while pgrep -u me -f server; do sleep 1; done', REFUSE),
    ('while pgrep jest; do sleep 1; done', PASS),
    ('while kill -0 4242 2>/dev/null; do sleep 5; done', PASS),
    ("cat > doc.md <<'EOF'\nwhile pgrep -f x; do sleep 1; done\nEOF", PASS),
    ("git commit -m 'never: while pgrep -f x; do sleep 1; done'", PASS),
]


def heavy_cases(work, home_on, home_off):
    app = work / 'app'
    (app / 'backend').mkdir(parents=True)
    (app / 'package.json').write_text(json.dumps({'scripts': {
        'test': "jest --maxWorkers='20%'", 'lint': 'eslint .', 'start': 'node main.js'}}))
    (app / 'backend/package.json').write_text(json.dumps({'scripts': {'test': 'jest'}}))
    husky = work / 'husky-repo'
    (husky / '.husky').mkdir(parents=True)
    (husky / '.git').mkdir()
    (husky / '.husky/pre-commit').write_text('npm test\n')
    plain = work / 'plain-repo'
    (plain / '.git').mkdir(parents=True)
    capped = ROOT / 'machine/capped'
    return [
        # the memory ceiling, only where the machine turned it on
        ('npx jest', app, home_on, REFUSE),
        ('npm test', app, home_on, REFUSE),
        ('npm run lint', app, home_on, REFUSE),
        ('cd backend && npm test', app, home_on, REFUSE),
        ('bash -c "npx jest"', app, home_on, REFUSE),
        (f'{capped} npx jest', app, home_on, PASS),
        (f'{capped} --cpus 5 npm test', app, home_on, PASS),
        ('npm start', app, home_on, PASS),
        ('ls -la && git status', app, home_on, PASS),
        ('git commit -m x', husky, home_on, REFUSE),
        (f'{capped} --cpus 5 git commit -m x', husky, home_on, PASS),
        ('git commit -m x', plain, home_on, PASS),
        ('npx jest', app, home_off, PASS),
        ('git commit -m x', husky, home_off, PASS),
        # a flag the script already passes, on every machine (006/T1, 16 Dec 2026)
        ('npm test -- --maxWorkers=4', app, home_off, REFUSE),
        ('npm run test -- --maxWorkers=4', app, home_off, REFUSE),
        ('npm test -- --runInBand', app, home_off, PASS),
        ('npx jest --maxWorkers=4', app, home_off, PASS),
    ]


def git(repo, *args, env=None):
    return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t',
                           '-c', 'core.hooksPath=/dev/null', *args],
                          capture_output=True, text=True, env=env)


def commit_msg(repo, message, role):
    msg = repo / '.git/COMMIT_EDITMSG_TEST'
    msg.write_text(message + '\n')
    env = dict(os.environ)
    env.pop('SDD_ROLE', None)
    env.pop('SDD_CODE_PATHS', None)
    if role is None:
        git(repo, 'config', '--unset', 'sdd.role')
    else:
        git(repo, 'config', 'sdd.role', role)
    return subprocess.run([sys.executable, str(COMMIT_MSG), str(msg)], cwd=repo,
                          capture_output=True, text=True, env=env).returncode


def stage(repo, path, text):
    p = repo / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    git(repo, 'add', path)


def commit_msg_cases(work):
    repo = work / 'product'
    repo.mkdir()
    git(repo, 'init', '-q')
    stage(repo, 'src/a.ts', 'x\n')
    expect('product: code with its task', commit_msg(repo, 'feat(012/T4): the enum [R3,AC2]', 'product'), 0)
    expect('product: code with no task', commit_msg(repo, 'feat: the enum', 'product'), 1)
    expect('product: a release', commit_msg(repo, 'chore(release): 3.1.0', 'product'), 0)
    expect('product: no type', commit_msg(repo, 'the enum', 'product'), 1)
    expect('product: a merge', commit_msg(repo, "Merge branch 'main'", 'product'), 0)
    git(repo, 'reset', '-q')
    stage(repo, 'README.md', 'x\n')
    expect('product: Markdown alone, no task', commit_msg(repo, 'docs: the readme', 'product'), 0)
    expect('no role: refused, with the fix', commit_msg(repo, 'the readme', None), 1)
    expect('role none: nothing checked', commit_msg(repo, 'the readme', 'none'), 0)

    # CI runs --rev over a pull request's commits (templates/ci-commit-check.yml)
    git(repo, 'reset', '-q')
    stage(repo, 'src/b.ts', 'y\n')
    git(repo, 'commit', '-q', '-m', 'feat(012/T5): b [R4]')
    good = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    stage(repo, 'src/c.ts', 'z\n')
    git(repo, 'commit', '-q', '-m', 'feat: c')
    bad = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    def rev(*shas):
        env = dict(os.environ, SDD_ROLE='product')
        return subprocess.run([sys.executable, str(COMMIT_MSG), '--rev', *shas], cwd=repo,
                              capture_output=True, text=True, env=env).returncode
    expect('--rev: commits that each name their task', rev(good), 0)
    expect('--rev: one commit of code with no task', rev(good, bad), 1)

    spec = work / 'spec'
    spec.mkdir()
    git(spec, 'init', '-q')
    tasks = 'specs/012-enum/tasks.md'
    def tick(shas):
        stage(spec, tasks, f'# 012\n\n- [x] **T4 — the enum** (R3)\n  Verify: `x`\n  Shas: {shas}\n')
        return commit_msg(spec, 'tasks(012): tick T4', 'spec')
    expect('spec: a tick with its sha', tick('backend 1a4d54ef'), 0)
    expect('spec: a tick with no sha', tick(''), 1)
    expect('spec: a tick with a placeholder beside a sha (002/T1)', tick('backend 1a4d54ef; spec repo SPECSHA'), 1)
    expect('spec: a tick with an angle-bracket placeholder (003/T8)', tick('backend 1a4d54ef, MRN-<patientId>'), 1)
    expect('spec: a tick with no commit, and why', tick('none (DNS, no repo)'), 0)
    # a fix is one file, templates/fix.md saved as its tasks.md: ticked, it
    # passes the same check (practices/spec-driven-development.md)
    fix = (ROOT / 'templates/fix.md').read_text()
    fix = fix.replace('- [ ] **T1', '- [x] **T1').replace(
        'Shas: <filled in when ticked — one per repo touched>', 'Shas: backend 1a4d54ef')
    stage(spec, 'specs/090-fix-x/tasks.md', fix)
    expect('spec: a tick in the one-file fix', commit_msg(spec, 'tasks(090): tick T1', 'spec'), 0)
    stage(spec, 'specs/090-fix-x/tasks.md', fix.replace('Shas: backend 1a4d54ef', 'Shas: '))
    expect('spec: a tick in the one-file fix, with no sha', commit_msg(spec, 'tasks(090): tick T1', 'spec'), 1)
    stage(spec, tasks, '# 012\n\n- [ ] **T4 — the enum** (R3)\n  Shas: backend 1a4d54ef\n')
    expect('spec: a tick of an unticked task', commit_msg(spec, 'tasks(012): tick T4', 'spec'), 1)


def link_cases(work):
    """hooks/link.sh in a spec repo: where it links, and the line it gives a
    repo whose hooks are its own."""
    def project(name, playbook_is_repo):
        spec = work / name
        spec.mkdir()
        git(spec, 'init', '-q')
        for part in ('hooks', 'tests'):
            shutil.copytree(ROOT / part, spec / 'playbook' / part)
        if playbook_is_repo:
            git(spec / 'playbook', 'init', '-q')
        return spec
    def run(spec, *args):
        return subprocess.run(['bash', 'playbook/hooks/link.sh', *args], cwd=spec,
                              capture_output=True, text=True)
    def link_of(path):
        return os.readlink(path) if os.path.islink(path) else ''
    def check(what, ok):
        expect(what, 0 if ok else 1, 0)

    spec = project('plain', False)
    run(spec, 'spec')
    check('installer: a plain-folder playbook/ leaves the spec repo its commit check',
          link_of(spec / '.git/hooks/commit-msg').endswith('playbook/hooks/git/commit-msg'))
    check('installer: a plain-folder playbook/ gives the spec repo no playbook pre-commit',
          not (spec / '.git/hooks/pre-commit').exists())

    spec = project('cloned', True)
    web = spec / 'web'
    web.mkdir()
    git(web, 'init', '-q')
    (web / '.husky').mkdir()
    (web / '.husky/commit-msg').write_text('#!/bin/sh\n')
    (web / '.husky/commit-msg').chmod(0o755)
    git(web, 'config', 'core.hooksPath', '.husky')
    out = run(spec, 'spec', 'web').stdout
    check('installer: playbook/ gets its own checks before each commit',
          link_of(spec / 'playbook/.git/hooks/pre-commit').endswith('tests/run.sh'))
    check('installer: playbook/ gets the private-word check on each message',
          link_of(spec / 'playbook/.git/hooks/commit-msg').endswith('tests/private-words.py'))
    line = next((l.split("spec: ", 1)[1] for l in out.splitlines() if 'own spec: ' in l), '')
    check('installer: a husky repo is given the line that chains the check', bool(line))
    with open(web / '.husky/commit-msg', 'a') as f:
        f.write(line + '\n')
    (web / 'a.ts').write_text('x\n')
    subprocess.run(['git', '-C', str(web), 'add', 'a.ts'])
    def commit(message):
        return subprocess.run(['git', '-C', str(web), '-c', 'user.name=t', '-c', 'user.email=t@t',
                               'commit', '-q', '-m', message], capture_output=True).returncode
    check('husky, chained: code with no task is refused', commit('feat: a') != 0)
    check('husky, chained: code with its task goes through', commit('feat(012/T4): a [R1]') == 0)
    check('installer: a chained husky repo is not told again',
          'own spec: ' not in run(spec, 'spec', 'web').stdout)


def as_a_hook_runs_it(work):
    """The whole suite, with git's variables set as a hook in a linked
    worktree has them, leaves that repo as it was."""
    repo = work / 'hooked'
    repo.mkdir()
    git(repo, 'init', '-q')
    (repo / 'kept.md').write_text('x\n')
    git(repo, 'add', 'kept.md')
    before = (git(repo, 'config', '--list', '--local').stdout, git(repo, 'ls-files', '--stage').stdout)
    gitdir = git(repo, 'rev-parse', '--absolute-git-dir').stdout.strip()
    env = dict(os.environ, GIT_DIR=gitdir, GIT_INDEX_FILE=gitdir + '/index',
               SDD_HOOKS_TEST_NESTED='1')
    run = subprocess.run([sys.executable, __file__], cwd=repo, env=env, capture_output=True, text=True)
    after = (git(repo, 'config', '--list', '--local').stdout, git(repo, 'ls-files', '--stage').stdout)
    expect('run as a hook: the suite passes', run.returncode, 0)
    expect('run as a hook: the hook\'s repo keeps its config and index', 0 if after == before else 1, 0)


def main():
    with tempfile.TemporaryDirectory() as t:
        work = pathlib.Path(t)
        home_on, home_off = work / 'home-on', work / 'home-off'
        (home_on / '.config/sdd-playbook').mkdir(parents=True)
        (home_on / '.config/sdd-playbook/memory-ceiling').touch()
        home_off.mkdir()
        for command, want in GIT_CASES:
            expect(f'guard-git: {command!r}', guard(GUARD_GIT, command, work, home_off), want)
        for command, cwd, home, want in heavy_cases(work, home_on, home_off):
            ceiling = 'ceiling on' if home == home_on else 'ceiling off'
            expect(f'guard-heavy ({ceiling}, in {cwd.name}): {command!r}',
                   guard(GUARD_HEAVY, command, cwd, home), want)
        commit_msg_cases(work)
        link_cases(work)
        if not os.environ.get('SDD_HOOKS_TEST_NESTED'):
            as_a_hook_runs_it(work)
    for f in failures:
        print(f)
    print(f'hooks: {cases - len(failures)} of {cases} cases as wanted')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
