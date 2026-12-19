#!/usr/bin/env python3
# machine/sync-projects, held to what it must move, what it must leave alone
# and what it must never do (push, switch a checkout, commit another
# session's staged file). The practice: practices/multi-repo-sdd.md ->
# Keeping the playbook current. Run by tests/run.sh, so CI runs it too.
import os
import pathlib
import shutil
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
LESSONS = ROOT / 'machine/unmerged-lessons'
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
        pbw = t / 'playbook-work'      # the playbook's own checkout, too
        git(t, 'clone', '-q', str(pb_origin), str(pbw))
        # what the session start runs, so a project's playbook/ can run it
        shutil.copytree(ROOT / 'hooks', pbw / 'hooks')
        (pbw / 'machine').mkdir()
        shutil.copy2(LESSONS, pbw / 'machine/unmerged-lessons')
        git(pbw, 'add', 'hooks', 'machine')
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

        # Lessons on branches of the playbook's checkout: one picked into
        # main as another commit, one merged into a main not pushed, one
        # left in a worktree of its own.
        git(pbw, 'branch', 'lesson/picked')
        git(pbw, 'branch', 'lesson/merged')
        git(pbw, 'worktree', 'add', '-q', '-b', 'lesson/left', str(t / 'pbw-left'))
        picked_wt = t / 'pbw-picked'
        git(pbw, 'worktree', 'add', '-q', str(picked_wt), 'lesson/picked')
        picked = commit(picked_wt, 'p.md', 'p', 'a lesson picked into main')
        c2 = commit(pbw, 'a.md', '2', 'two')
        git(pbw, 'cherry-pick', picked)   # after two: another commit, same change
        c3 = commit(pbw, 'a.md', '3', 'three')
        git(pbw, 'push', '-q', 'origin', 'HEAD:main')
        commit(t / 'pbw-left', 'l.md', 'l', 'a lesson left on its branch')
        merged_wt = t / 'pbw-merged'
        git(pbw, 'worktree', 'add', '-q', str(merged_wt), 'lesson/merged')
        git(merged_wt, 'merge', '-q', '--ff-only', 'main')
        commit(merged_wt, 'm.md', 'm', 'a lesson merged, main not pushed')
        git(pbw, 'merge', '-q', '--ff-only', 'lesson/merged')
        git(switched, 'switch', '-q', '-c', 'chore/playbook-older')  # switched by hand, not merged
        commit(switched, 'b.md', 'x', 'the switch')
        git(switched, 'switch', '-q', 'main')

        listing = home / '.config/sdd-playbook/projects'
        listing.write_text('# the projects\n' + ''.join(
            f'{p}{" pr" if p in (pulls, switched) else ""}\n'
            for p in (plain, lesson, copies, branch, behind, pulls, alone, switched))
            + f'{pbw} playbook\n')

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

        lessons = out.split("Lessons not in the playbook's main", 1)[-1] if "Lessons not in" in out else ''
        check("the playbook's own checkout is read, not synced",
              line(out, pbw) == '' and git(pbw, 'rev-parse', 'HEAD') != c3)
        check('a lesson left on a branch is listed, with its folder',
              f'{pbw}: branch lesson/left holds 1 commit not in main' in lessons
              and f"in {t / 'pbw-left'}" in lessons)
        check("a main holding a merged lesson says it is not pushed, and the branch is not listed again",
              f'{pbw}: main holds 1 commit not pushed' in lessons and 'lesson/merged' not in lessons)
        check('a lesson main holds as another commit is not listed',
              'lesson/picked' not in lessons)
        check("a lesson in a project's playbook/ is listed",
              f"{lesson / 'playbook'}: main holds 1 commit not pushed" in lessons)

        session = subprocess.run(['bash', 'playbook/hooks/link.sh', '--session', 'single'],
                                 cwd=lesson, capture_output=True, text=True).stdout
        check("the session start lists the lessons, its playbook/'s and the playbook checkout's",
              "lessons not in the playbook's main" in session
              and f"{lesson / 'playbook'}: main holds 1 commit not pushed" in session
              and 'lesson/left' in session)
        quiet = subprocess.run(['bash', 'playbook/hooks/link.sh', '--session', 'single'],
                               cwd=plain, capture_output=True, text=True,
                               env=dict(os.environ, SDD_PROJECTS=str(t / 'none'))).stdout
        check('a session start with no lesson waiting says nothing of lessons',
              'lessons not in' not in quiet)
        twice = subprocess.run([str(LESSONS), str(pbw), str(t / 'pbw-left')],
                               capture_output=True, text=True,
                               env=dict(os.environ, SDD_PROJECTS=str(t / 'none')))
        check("a clone and its worktree are one repo, read once",
              twice.stdout.count('lesson/left') == 1 and twice.returncode == 1)

        again = sync()
        check('a second run finds the moved project up to date',
              'up to date' in line(again.stdout, plain) and git(plain, 'rev-parse', 'HEAD~1') == before[plain])
        check('a second run does not make the pull-request branch again',
              'waiting' in line(again.stdout, pulls))
        only = t / 'only-plain'
        only.write_text(f'{plain}\n')
        clean = subprocess.run([str(SYNC)], capture_output=True, text=True,
                               env=dict(os.environ, SDD_PROJECTS=str(only)))
        check('with nothing skipped and no lesson waiting, the exit is 0',
              clean.returncode == 0 and 'Lessons not in' not in clean.stdout)
        only.write_text(f'{plain}\n{pbw} playbook\n')
        waits = subprocess.run([str(SYNC)], capture_output=True, text=True,
                               env=dict(os.environ, SDD_PROJECTS=str(only)))
        check('a lesson waiting alone makes the exit 1', waits.returncode == 1)

    if failures:
        print('sync-projects: ' + '; '.join(failures), file=sys.stderr)
        return 1
    print(f'sync-projects: {cases} of {cases} cases as wanted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
