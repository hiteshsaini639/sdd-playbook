# Local development

The whole product runs on a laptop with one command, the same way every time.

- **One command starts everything**: `pnpm dev` (or the stack's equivalent) runs
  every app in parallel. The database runs in a container started once.
  Document the command and the container in the constitution.
- **Fixed ports, and every service fails rather than moves.** A dev server that
  quietly takes the next free port comes up on an origin the API's allow-list
  and the mail links do not name, and fails somewhere unrelated. Set strict-port
  options. When a port is busy, free it; never pass another one.
- Keep a **port table** in the constitution: each service, its port, what
  starts it. That includes test instances, which get their own ports so they
  never seed into the instance someone is browsing.
- **A committed env example** lists every variable with dev values and no real
  secret. Every environment uses **the same variable list with different
  values**. Never branch code by environment name.
- **A session reads a real env file by its names, never its values**:
  `sed 's/[:=].*//' .env.local`, then one value it needs with its secret
  part cut out. A grep on a prefix (`^SQS`) prints the keys beside the
  setting wanted. Learned surveying the records app's backend (30 Nov 2026), when a
  grep for the database host printed AWS keys into the session.
- Prefer failing over guessing on secrets. A missing signing key that falls
  back to a random one "works" and then signs everyone out on every restart.
  Say which variables fail quietly, in the example file.
- **Seed commands** create the first admin and dev users. Nobody inserts rows by
  hand to log in.
- **A test database** separate from the dev one, created by a setup script. The
  harness refuses to run against anything else (`data-conventions.md`).
  Where checkouts share it, the test command locks it for the run
  (`side-sessions.md` → "Shared resources guard themselves").
- **A test that starts a dev server gives it a folder of its own and no cache
  on disk.** The server goes on reading its cache after `close()`, so
  deleting the folder at the end can stop the whole process: every test in the
  file passes and the file fails. For Next with Turbopack:
  `experimental: { turbopackFileSystemCacheForDev: false }`, set only when the
  test's folder is. A file reported as failed with no failed test in it means
  its process ended badly: read its last lines, not the tests'. (A school's
  site, 23 Dec 2026: "Failed to restore Data for TaskId" on CI after 23 green
  tests; it never came up on the laptop until the cache was on disk.)
- The health check, the seed and the test setup are the first three things a
  new machine runs. If they don't get it working, the README is wrong.
