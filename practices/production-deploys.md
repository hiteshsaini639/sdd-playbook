# Production deploys

Read this when writing or changing the script that puts a new version on a
server. The day a deploy goes wrong is the first time most rollbacks run, so
both halves, going forward and going back, are proven before then.

## The script keeps the way back
- **Tag the running version before the pull** (`:previous`), and go back to
  that tag. Do not note its id: an image can be dropped once the pull takes
  `latest` off it, even while its container runs. [1]
- **Wait for healthy, with a limit.** Not healthy in time: put `:previous`
  back, start it, wait for it too, and fail the run so someone sees it.
- **A failed migration stops before the restart.** A rollback does not undo a
  migration, so one only adds: the version before must run on the new tables
  (`production-only-testing.md`).
- **One deploy at a time.** Two at once can each take the other's version as
  the one to go back to.
- **What starts the version goes back with it.** Keep the compose file (or unit
  file) of each version beside its image tag: a fault in that file fails the
  health check too, and the old image started with it fails the same way. [2]
- **Remove only this app's old image.** A prune on a shared server reaches the
  other apps' images as well.
- Say in the runbook that after a rollback the registry's `latest` is still the
  version that failed.

## A second app in the same repo
- **Before adding a file, read which pipelines watch its folder** (`paths:`). A
  new app's script put beside the old one's redeploys the old app when it
  merges. Give each app's scripts a folder of its own, and hold it with a test
  that lists every file able to start each pipeline. [3]
- **Decide "did this app change?" against the commit that is live**, read from
  the image last marked live, not against the push before. GitHub keeps one
  waiting run and drops the others, so the push before may hold code that never
  deployed. [4]

## A set-up command that asks questions
Before calling one done, run it through a real terminal (`script -qefc
"<command>" /dev/null`) with a time limit, and wait for it to **end**. Piped
input closes by itself and a keyboard does not, so a command that never closes
its reader passes every piped test and hangs for the person who runs it. [5]

## The rollback is run before it is needed
The server's steps live in a script the workflow sends, not inside the
workflow file, so a test can run the same script against throwaway local
containers and a local registry. It covers a healthy version, one that never
becomes healthy, a migration that fails, and what is left on the disk after.
Publish the test's images under another name than the one the script pulls, so
that only the pull moves the tag, as on the server. Use the image store the
server uses (`docker info`): they differ in what they keep. [1]

## A check straight after a switch
After `nginx -s reload` the old workers and the new ones both take requests
for a moment, so one right answer does not mean the switch is over: the next
may come from an old worker. A test or a script that switches waits until none
of the workers from before is a `worker process` (an ending one is titled
`worker process is shutting down`), and then checks once. The same holds for
any server that hands over while it runs. [6]

## Before a release day, the hosting plan
Read when the server's plan and the domain expire, and whether each renews
by itself. The date goes in the release's checklist and in the calendar of
the person who pays, a month ahead. Nothing on a switched-off server can
send the alarm: a check from outside it does
(`unattended-job-alerts.md` → A check-in, watched from elsewhere). A plan
expired on one release day, and production was down for over seven hours
(the health app, 23 Dec 2026; `verification-harness.md`, story 15). What to set up
once, so that no release day has to find it: `production-setup.md` → Renewals.

## Where these rules came from
1. A school's app, 22 Dec 2026: the first script noted the running image's id
   before `docker pull`. Its test said "No such image" when it went back, on
   Docker's containerd store, which the server used too. The rollback would
   have failed the first time it was needed.
2. The same app, 23 Dec 2026: found on reading its second deploy script again,
   before its first run. Only the images went back.
3. The same app, 23 Dec 2026: the new platform's scripts were first written in
   `scripts/deploy/`, which the live app's pipeline watches. Caught before the
   merge.
4. The same app's plan, 22 Dec 2026, for three merges close together of which
   the last is documents only.
5. The same app, 22 Dec 2026: the command that makes the first login wrote its
   rows and never returned to the shell. Its piped test was green.
6. The same app, 23 Dec 2026: a test asked until one answer was right and then
   once more, and failed a pull request that had changed nothing near it. Run
   50 times on a throwaway nginx, that wait let an old answer through 8 times;
   waiting for the old workers, none.
