# Errors, mailed from the server

How a small team hears of every failure in production, with no error service
to pay for and no log leaving the machine. The server reads its own log and
sends two kinds of mail. Read this before building it for a project, and when
one of its mails arrives.

## Two mails
- **The alert,** within 15 minutes, only for a kind of error never seen before. One
  mail holds all the new kinds of that run. A kind alerted once is never alerted
  again.
- **The digest,** once each morning, for the day before: each kind of error and
  warning once, with its count, its first and last time, whether it is new, and one
  sample. Then each start of the service with the version it ran, and each time it
  fell over.

The digest comes on a quiet day too and says so, so a morning without it is itself
the alarm (`unattended-job-alerts.md` → Only failures post, the exception). Its
subject begins with the number of errors.

## A kind, not a line
Two lines are one kind when they are equal in:
- the level and the logger;
- the text, with every number, id, address and time replaced by one sign;
- for a failure, the types in its chain and the class and method of the first frame in
  your own code, **without the line number**: a release that moves a line then makes
  no new kinds.

The job keeps two small files: every kind ever seen with its first time, and the place
in the log it has read to. It needs no database.
- **The first run records the last 30 days' kinds and mails nothing.** Otherwise the
  first hour brings an alert for every old fault. Read that list by hand once: it is
  the first list of things to fix.
- **If its place is lost,** it reads a short way back, and the next digest says so.

## Before the job: the log
- **One record per event,** so that nobody's typed text can pass for an error line, and
  one script that reads it (`unattended-job-alerts.md` → A log a job reads is one
  record per event). Do this first. [1]
- **No personal data and no secret in a log line** (`production-setup.md` → The server).
  The mail shows what the log holds. The job also blanks out its own secrets, and a
  sample stops after 20 lines.

## How it runs
- Beside the backup job, if the project has one of its own: the same mail settings and
  the same failure alert. The alert runs every 10 minutes and the digest once a day,
  with one lock between them.
- **Its own failure is told.** A mail not sent, a log not read or a file not written
  ends the run as failed, and the scheduler's alert mails that.
- **A test alert** is one command. It says it is a test and that nothing failed, reads no
  log and changes no file.
- **Production alone.** A test server's errors teach people to skip the mail.
- **A change to the log's form stops the alert first.** Stop its timer, deploy, install the
  new reader, start the timer. An old reader takes new records for nothing and moves its
  place past them.

## When a mail comes
- **Each kind ends in an issue, or in a dismissal with its reason.** Never in "seen".
- **The fix names the kind,** and the first digest after its release is read to see it
  gone. [2]
- **Noise is fixed where it is logged,** not filtered in the mail. A visitor who closes a
  video isn't an error, so the server logs it lower. A mail with a line everyone skips
  soon has all its lines skipped.

## Setting it up on a server
1. The log is records, and holds no personal data.
2. The job's settings: the service it reads, the mailbox, the mail login.
3. The alert once by hand: it lists the last 30 days' kinds and mails nothing.
4. The test alert: it arrives.
5. The digest once by hand, for yesterday: it arrives.
6. Both timers on. The next morning's digest comes by itself, and someone says it came.

## What it doesn't see
The service being down (a check from outside), a scheduled job that never ran
(`unattended-job-alerts.md`), errors in a browser, and an app's crashes.

## Where these rules came from
The health app, live since 20 Nov 2026: a script and two timers, reading the system's
log.
1. It shipped reading plain text lines. Its security review found that a visitor could
   put a line break in a value and so write an "error" into the owner's mail. The
   records came two weeks later.
2. The same: one of the first digests showed a closed video logged as a server error. It was
   filed, fixed and released on 4 Dec, and the next digest no longer had it.
