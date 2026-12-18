#!/usr/bin/env python3
# machine/sync-projects, held to what it must move, what it must leave alone
# and what it must never do (push, switch a checkout, commit another
# session's staged file). The practice: practices/multi-repo-sdd.md ->
# Keeping the playbook current. Run by tests/run.sh, so CI runs it too.
import os
import pathlib
import subprocess
import sys
import tempfile

# As a pre-commit hook this inherits GIT_DIR and the like: every git below
# would land in the repo being committed (tests/hooks.test.py, 16 Dec 2026).
for name in subprocess.run(['git', 'rev-parse', '--local-env-vars'],
                           capture_output=True, text=True).stdout.split():
    os.environ.pop(name, None)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SYNC = ROOT / 'machine/sync-projects'
failures = []
cases = 0


def check(what, ok):
    global cases
    cases += 1
    if not ok:
        failures.append(what)


def git(cwd, *args, env=None):
    r = subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=True, env=env)
    if r.returncode:
        raise RuntimeError(f'git {" ".join(args)} in {cwd}: {r.stderr}')
    return r.stdout.strip()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        home = t / 'home'
        (home / '.config/sdd-playbook').mkdir(parents=True)
        os.environ.update({
            'HOME': str(home), 'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t',
            'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t',
            # submodules from a folder, as a test needs them
            'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'protocol.file.allow',
            'GIT_CONFIG_VALUE_0': 'always',
        })

        def commit(repo, path, text, message):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
            git(repo, 'add', path)
            git(repo, 'commit', '-q', '-m', message)
            return git(repo, 'rev-parse', 'HEAD')

        pb_origin = t / 'playbook.git'
        git(t, 'init', '-q', '--bare', '-b', 'main', str(pb_origin))
        pbw = t / 'playbook-work'
        git(t, 'clone', '-q', str(pb_origin), str(pbw))
        c1 = commit(pbw, 'a.md', '1', 'one')
        git(pbw, 'push', '-q', 'origin', 'HEAD:main')

        def project(name):
            origin = t / f'{name}.git'
            git(t, 'init', '-q', '--bare', '-b', 'main', str(origin))
            p = t / name
            git(t, 'init', '-q', '-b', 'main', str(p))
            git(p, 'remote', 'add', 'origin', str(origin))
            commit(p, 'README.md', name, 'start')
            git(p, 'submodule', 'add', '-q', str(pb_origin), 'playbook')
            git(p, 'commit', '-q', '-m', 'playbook')
            git(p, 'push', '-q', '-u', 'origin', 'main')
            return p

        plain, lesson, copies, branch, behind, pulls, alone, switched = (
            project(n) for n in ('plain', 'lesson', 'copies', 'branch', 'behind', 'pulls', 'alone', 'switched'))
        commit(switched, 'specs/_templates/spec.md', 'x', 'its own template, still on main')
        git(switched, 'push', '-q', 'origin', 'main')
        git(alone, 'remote', 'remove', 'origin')
        commit(lesson / 'playbook', 'lesson.md', 'x', 'a lesson never pushed')
        commit(copies, 'specs/_templates/spec.md', 'x', 'its own template')
        git(copies, 'push', '-q', 'origin', 'main')
        git(branch, 'switch', '-q', '-c', 'feat')
        other = t / 'behind-other'
        git(t, 'clone', '-q', str(t / 'behind.git'), str(other))
        commit(other, 'b.md', 'x', 'from another machine')
        git(other, 'push', '-q', 'origin', 'main')
        (plain / 'notes.md').write_text('another session')
        git(plain, 'add', 'notes.md')

        c2 = commit(pbw, 'a.md', '2', 'two')
        c3 = commit(pbw, 'a.md', '3', 'three')
        git(pbw, 'push', '-q', 'origin', 'HEAD:main')
        git(switched, 'switch', '-q', '-c', 'chore/playbook-older')  # switched by hand, not merged
        commit(switched, 'b.md', 'x', 'the switch')
        git(switched, 'switch', '-q', 'main')

        listing = home / '.config/sdd-playbook/projects'
        listing.write_text('# the projects\n' + ''.join(
            f'{p}{" pr" if p in (pulls, switched) else ""}\n'
            for p in (plain, lesson, copies, branch, behind, pulls, alone, switched)))

        def pin(repo, rev='HEAD'):
            return git(repo, 'ls-tree', rev, 'playbook').split()[2]

        def heads():
            return {p: git(p, 'rev-parse', 'HEAD') for p in (plain, lesson, copies, branch, behind, pulls, alone)}

        def sync(*args):
            return subprocess.run([str(SYNC), *args], capture_output=True, text=True)

        def line(out, p):
            return next((l for l in out.splitlines() if l.startswith(f'{p}:')), '')

        before = heads()
        dry = sync('--dry-run')
        check('a dry run changes no checkout', heads() == before)
        check('a dry run says what it would do', 'would move the pin' in line(dry.stdout, plain))
        check('a dry run makes no worktree', not (t / f'pulls-playbook-{c3[:7]}').exists())

        origin_main = git(t / 'plain.git', 'rev-parse', 'main')
        run = sync()
        out = run.stdout
        check('skipped projects make the exit 1', run.returncode == 1)

        check('the pin moves to main', pin(plain) == c3)
        check('the commit names the playbook commit',
              git(plain, 'log', '-1', '--format=%s') == f'chore: playbook to {c3[:7]}')
        body = git(plain, 'log', '-1', '--format=%b')
        check('the body lists what the move brings', '- three' in body and '- two' in body)
        check('the commit holds playbook alone',
              git(plain, 'show', '--format=', '--name-only', 'HEAD') == 'playbook')
        check("another session's staged file stays staged and uncommitted",
              git(plain, 'diff', '--cached', '--name-only') == 'notes.md')
        check('nothing is pushed', git(t / 'plain.git', 'rev-parse', 'main') == origin_main)

        check('a lesson on no remote holds its project back',
              pin(lesson) == c1 and 'to push to the playbook first' in line(out, lesson)
              and 'a lesson never pushed' in line(out, lesson))
        check('a project with its own templates is skipped until it switches',
              pin(copies) == c1 and 'specs/_templates' in line(out, copies))
        check('a checkout on another branch is left alone',
              git(branch, 'branch', '--show-current') == 'feat' and pin(branch) == c1
              and 'not main' in line(out, branch))
        check('a checkout behind its remote is skipped',
              pin(behind) == c1 and 'pull first' in line(out, behind))

        check('a pull-request project whose branch waits is not held back by the copies its main still has',
              'waiting' in line(out, switched))
        check('a project with no remote takes the commit on its main, with nothing to push',
              pin(alone) == c3 and f'{alone}: git -C' not in out)

        wt = t / f'pulls-playbook-{c3[:7]}'
        pr_branch = f'chore/playbook-{c3[:7]}'
        check('a pull-request project leaves its checkout alone',
              git(pulls, 'rev-parse', 'HEAD') == before[pulls] and pin(pulls) == c1)
        check('a pull-request project gets a branch from its remote, in a worktree',
              wt.is_dir() and git(wt, 'branch', '--show-current') == pr_branch
              and git(wt, 'rev-parse', 'HEAD~1') == git(pulls, 'rev-parse', 'origin/main'))
        check("the branch's commit moves the pin alone",
              pin(wt) == c3 and git(wt, 'show', '--format=', '--name-only', 'HEAD') == 'playbook')
        check('the pull-request branch is not pushed',
              git(t / 'pulls.git', 'branch', '--list', pr_branch) == '')

        again = sync()
        check('a second run finds the moved project up to date',
              'up to date' in line(again.stdout, plain) and git(plain, 'rev-parse', 'HEAD~1') == before[plain])
        check('a second run does not make the pull-request branch again',
              'waiting' in line(again.stdout, pulls))

    if failures:
        print('sync-projects: ' + '; '.join(failures), file=sys.stderr)
        return 1
    print(f'sync-projects: {cases} of {cases} cases as wanted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
