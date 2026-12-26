# Verification harness

An agent should never finish with "I think it works". Each repo gives it a
fixed set of checks to run and fixed identities to run them as, so that
"done" means "the named checks are green".

## Checks, declared once per repo
Each product repo lists its checks in one place: its agent guide
(`CLAUDE.md`), under **Checks**. They are commands, not prose, in three tiers:

| Tier | When | Scope |
|---|---|---|
| **fast** | before every commit | the tests for what changed, plus the build/compile step |
| **full** | before a task is ticked or a branch merged | the whole test suite |
| **smoke** | after every deploy | a handful of requests against the running environment |

A fourth check is not a command: the **local run**, by hand, for a change a
person sees or two surfaces share. When it runs, who it runs as, and what it
records: `local-run-check.md`.

Task `Verify:` lines name these tiers ("fast, then full") and add only what
is specific to the task. The commands themselves live in the repo, where they
change (`single-source-of-truth.md`).

Checks run cheapest first, at the priority and pace the machine's row
allows (`feature-loop.md` → Machine limits).

## A change to how classes are wired boots the app once
Unit tests build a class with its dependencies mocked, so they never resolve
the app's real dependency graph. A task that adds or changes a constructor
dependency, or a module import, is verified by starting the app once, where
the start touches nothing shared (a local database), and its task's `Verify:`
names that start. [1]

A local database is not enough to make a start touch nothing shared. The
app may also listen on message queues, or reach mail, storage or a partner,
through settings in the same env file. Before the first boot, find each
outside service the app starts with and switch it off for the run by an
environment variable (the env file does not override one already set);
while the app runs, list its connections (`ss -tnp`) and stop it at once if
any goes beyond the machine. [2]

## Known red
A check that is red on `main` for a reason outside the task (missing local
infrastructure, a known bug) is listed under **Checks → Known red**, with its
issue ID. Agents skip past it instead of rediscovering it. The list is meant
to shrink: every entry is an open issue.

A known red is fixed before a release build, never carried into one. A
build server that runs the tests before it builds stops on it, even when a
local build of the same commit, which runs none, went through. [3]

## CI before a merge
One green CI run of the required checks is enough to merge. A run is
repeated only when an acceptance criterion names repeated runs, or the
owner agrees: each one is minutes of someone waiting. A test that passes
only sometimes is an issue to file, not a reason to rerun until green.

An older branch, such as a release branch cut from `production`, lacks the
test fixes `main` gained since. When its run is red only on a test whose
issue is fixed on `main`, rerun it once at the owner's word, open no new
issue, and name it in the release's record. [4]

When two pull requests in one repo both change `.github/workflows/`,
the one merged second makes a workflow file neither branch holds. A
`gh` login without GitHub's `workflow` permission is refused that merge
("refusing to allow an OAuth App to create or update workflow"), even
though its pushes went through. Merge the default branch into the
second branch first and push that (git, not the API). [5]

## A test waits on the event, not the clock
When writing a test that waits for something (a page loaded, a dialog
closed, a request answered), wait on that thing itself, with the runner's
own limit as the only clock. Never a short fixed wait, nor the test
library's default one, chosen because it passed on an idle machine: a
loaded machine or CI runner misses it, and the next test fails on what
the first left behind. A fourth failure of this kind makes it a check
(`machine-checks.md`). [6] A test of how long something takes sets its
limit from the user's budget, not the workstation's time: CI's runner is
slower. [13]

The event must be one the test can see change. Postgres snapshots
`pg_stat_activity` once per transaction, so a test polling it for "the
other request waits on my lock" asks outside any transaction, never from
the lock's holder. [7]

A test that swaps the clock stops a poll with the timers it was started
with, or never ends. [14]

## Tests run in one time zone everywhere
When setting up a repo's test scripts, pin the time zone they run in (`TZ`),
the same on every workstation and in CI. A page that shows a time in the
viewer's zone gives a different date at 04:00 in Kolkata than at 22:30 UTC, so
a test that reads it passes where it was written and fails only in CI. [8]

## Scripts are tested on the server's tools
When a test image or container runs scripts that will run on a server, give
it the server's version of every tool those scripts call, not only of the one
known to differ. A newer release can behave differently. Write the server's OS release
and tool versions where the deploy is described, and have the image's build
fail when a version is not the server's. [9]

## A stand-in refuses what the real service refuses
Before a test stands something in for an outside service, list the fields each
call takes from that service's own page, and refuse any other. One kinder than
the real one stays green until the first real use. [16]

## A form test saves the way a person does
When testing a form whose boxes check what was typed only once they are left
(on blur), also save without leaving the box: type, then press Enter in it, or
press Save straight away. Enter, and a phone keyboard's Go, send the form with
the focus still in the box, and a test helper's click on Save does not take it
off either, so a test that leaves every box before saving never sees what a
person sees. [10]

## A check on a deployed environment gets no answer
When a check after a deploy times out with no answer at all, not an error
status, look at the host before blaming the check or the release.
- Still silent, SSH too: open the hosting account. Its status page never
  shows one unpaid plan; the server's own page does. [15]
- Answering again: read the kernel log for that minute. A virtual machine
  its host froze says so (an RCU stall, "rcu_sched kthread starved"). [11]

## Known vulnerabilities in what ships
Tests prove the code does what it should; they say nothing of the
libraries under it. At each release, list what ships (a Software Bill of
Materials: each surface's resolved dependencies, without test and build
tools) and read every component against OSV (osv.dev; only names and
versions are sent). Each high or critical finding is an issue before the
release goes: bumped, or judged out of reach with the reason written.
Between releases, read it on a schedule, since a library already deployed
can be found vulnerable any day. A count a tool prints is not a reading:
file it with each finding judged, or it sits. [12]

## Identities for tests
Tests never create users by hand and never go looking for a token. The test
sources provide one fixture that:
- builds an authenticated principal for each role; and
- mints a token signed with the **test profile's** secret, for the full
  filter-chain path.

The fixture seeds only in-memory or throwaway test databases.

## Identities for deployed environments
Smoke checks that need a login use a dedicated **smoke account per role**:
- on non-production environments only;
- holding no real user data, and able to reach none;
- with credentials kept where the environment's other secrets are kept,
  never in git, never in a doc;
- rotated whenever those secrets are.

Production smoke checks use unauthenticated endpoints (health, public
lookups) only. A standing credential into production for automation is a
standing breach.

## Definition of done, for an agent
- fast and full are green, or red only on the Known red list;
- after a deploy, smoke is green;
- the task records which checks it ran and their results.

## Where these rules came from
1. The records app's 001 (2026-12-04): T12 added a service to a builder's constructor
   without the `forwardRef` its circular module needed. Every unit test was
   green, and the first real start failed in the sandbox run.
2. The records app's 004/T8 (2026-12-10): a boot against the laptop's MongoDB also
   listened for about 20 seconds on 13 shared dev SQS queues, through
   `.env.local`. It took no message, and earlier boots had done the same
   unseen.
3. The health app, 2026-12-14: the iOS 3.1.0 run on Codemagic stopped after its
   tests on a red filed three weeks before, which the Android bundle, built
   locally, never ran.
4. The health app's 062 release (web #72, I491).
5. The health app's 069: web #76, after 068's #75 (2026-12-16).
6. Three of one project's tests failed this way in one month, each fixed
   alone (the health app's I378, I510, I560).
7. FruitFitz 018 `RISK_check_races_a_save`: green on the workstation, red
   on CI (23 Nov).
8. FruitFitz 034's feature loop ran green in Asia/Kolkata, and its pull
   request failed in UTC on a sign-off date (#50, I87, 27 Nov).
9. The health app's 067: its journal reader passed every test on the image's jq 1.7
   and read nothing on preprod's jq 1.6. There, a `try` catches the `break`
   that `first(...)` stops with, so an answer meant to come once came once
   per entry. The image already pinned rclone to the server's version, but
   took jq from its base (067/T10a, 3 Dec).
10. FruitFitz 034's change-the-shift dialog said nothing at all when `abc`
    was typed and Enter pressed, while its test, which left each box first,
    passed (034/T11's review, 26 Nov).
11. A 60 s freeze right after a web deploy looked like the nginx reload's
    fault (the health app's I562).
12. The health app, 7 Dec 2026: web's `npm install` had printed "108
    vulnerabilities" in October, filed at S3 unread (I345). About sixty
    features and a dozen production releases later, the first reading,
    made for a regulator's file, found four critical findings in the
    backend's embedded Tomcat and twelve high in web's HTTP client, all of
    them already on production.
13. FruitFitz 035 `RISK_repeat_check_in_time`: 50 ms against about 40 ms on
    the workstation, best of five; the pull request's runner took 107 ms
    (#60, 19 Dec 2026). Set to 250 ms, under a draft's one-second budget.
14. FruitFitz 037/T9 (Dec 2026): a poll cleared under mocked timers kept its
    real interval, and the test run hung.
15. The health app, 23 Dec 2026: the server went silent a minute after a
   release's web deploy. The session recorded a freeze, as in 11; the
   hosting plan had expired that day and the provider had switched the
   server off, for over seven hours.
16. The backup job's set-up, 26 Dec 2026: it sent the account's ID with every
    call to the store. The stand-in checked three calls of nine; the store
    refused two others on the owner's first run.
