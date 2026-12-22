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
- **Remove only this app's old image.** A prune on a shared server reaches the
  other apps' images as well.
- Say in the runbook that after a rollback the registry's `latest` is still the
  version that failed.

## The rollback is run before it is needed
The server's steps live in a script the workflow sends, not inside the
workflow file, so a test can run the same script against throwaway local
containers and a local registry. It covers a healthy version, one that never
becomes healthy, a migration that fails, and what is left on the disk after.
Publish the test's images under another name than the one the script pulls, so
that only the pull moves the tag, as on the server. Use the image store the
server uses (`docker info`): they differ in what they keep. [1]

## Where these rules came from
1. A school's app, 22 Dec 2026: the first script noted the running image's id
   before `docker pull`. Its test said "No such image" when it went back, on
   Docker's containerd store, which the server used too. The rollback would
   have failed the first time it was needed.
