# What production needs before its first real user

Read this before a product's first production release, and again when one is
handed over. It is the list of what keeps a live product safe and tells its
owner when something is wrong. Each line's how is on its own page. A line
with no page yet says so.

## The list
"Done" means seen working on the server itself, not written in a repo.

| # | What | Done when | How |
|---|---|---|---|
| 1 | **Settings and secrets** come from the environment | the server refuses to start with one missing; production can't be started with a local-only setting | `local-dev.md`, `transactional-mail.md` |
| 2 | **The server is closed** | → The server, below | below |
| 3 | **The schema is migrations** | the release runs them, and the app only checks | `data-conventions.md` |
| 4 | **A deploy has a way back** | the way back was run before it was needed; a copy of the database is made first | `production-deploys.md` |
| 5 | **A deploy is checked** | a smoke test asks the live site, and waits for the new version's own id in the answer | `verification-harness.md` |
| 6 | **Backups** | a copy was restored and counted, and one is kept outside the server, which can't delete it | `server-backups.md` |
| 7 | **A lost server** | someone built a new one from the backup alone, and timed it | `rebuild-rehearsal.md` |
| 8 | **Errors are mailed** | the test alert and one morning's digest arrived | `error-mails.md` |
| 9 | **Silent jobs are noticed** | each nightly job tells a watcher outside the server, and stopping it brought a mail | `unattended-job-alerts.md` |
| 10 | **The site is watched from outside** | stopping it, or its test copy, for five minutes brought a mail | `work/W3-watching-live-apps.md` |
| 11 | **Renewals** | → Renewals, below | below |
| 12 | **Libraries** are read for known holes | on each pull request, each week and at each release | `verification-harness.md` |
| 13 | **Sign-in, limits and public forms** | a wrong password, a flood and a stranger's form were each tried | `auth-sessions.md`, `api-surfaces.md`, `public-forms.md` |
| 14 | **The privacy page** is true | it was checked against the live data and names who stores the copies | `public-forms.md`, `server-backups.md` |
| 15 | **An app can be made to update** | the gate is in version 1 | `forced-update.md` |
| 16 | **One list for a release** | its first step is the open findings, its last the record | `learning-loop.md` |

**The order.** 1 to 6 before any real person's data. 8 to 11 before anyone
relies on it. 7 within the first months: it needs a real backup to work from.

**One mailbox for the project** gets every mail in this list. It is not a
person's own and not the support address, so it can be handed over whole, and
an alert isn't lost among customers' mail. Decide who reads it, and when.

## The server
- **The database listens on its own machine alone**, and has no login that
  works from another host. No database admin page is open to the internet.
- **The app's database login only reads and writes rows.** The migrations run
  as a second login. A hole in the app then can't change the schema or read a
  neighbour's.
- **SSH takes keys only,** and each key has a name someone can put to it.
- **The firewall covers IPv6 as well as IPv4.** They are two sets of rules, and
  tools often show one. Read both, from outside too. [1]
- **What nobody uses is off:** a mail server, FTP or a hosting panel that came
  with the machine. Stopped, and its port closed.
- **Files people send are outside the web's folders,** readable by the app's user
  alone.
- **A log line holds no personal data and no secret:** an id, a code or a count
  is enough. A test fails when a new log call breaks this. Error mails depend on it.
- **Updates have a day.** Write down where the database's package comes from, and
  who takes its patches, how often.

After any sign of a stranger, look before changing anything: keys, scheduled
jobs, logins, open ports and new files under the web's folders. Then change every
password the server holds.

## Renewals
The hosting plan, the domain and any certificate that doesn't renew itself. Each
once stopped a product while its code was well. [2]
- **Ask who pays and which address the warnings go to.** They go to the account's
  holder, often a client, and to nobody else.
- **Turn on auto-renew,** and hear from the holder that the card works.
- **A reminder from outside the server, a month ahead, that stays until a person says
  it is paid.** A check on the watcher of line 9 does this, once a year.
- **A domain's end date is no proof of payment.** The registry may renew a `.com` by
  itself and show the new year, while the seller waits for the money and then parks
  it.
- **A parked domain is hard to see.** Its address leads to someone else's page, on
  IPv4 only perhaps, and a watcher may say nothing. Each morning ask the domain's own
  name servers for its addresses and its mail server, and tell when one isn't yours.

## What isn't covered yet
Errors in people's browsers and crashes in a mobile app: no project here has built
that yet (`work/W3-watching-live-apps.md`). Say so in the project's runbook, so
that a quiet mailbox isn't read as "all well".

## Where these rules came from
Most of it runs on the health app. The backup job in `server-backup/` is the food
business's, and it copies Postgres alone: the health app's own job does the same for
MariaDB and for its files. The daily look at the domain's records is only planned, so it
isn't proven yet.
1. The health app's server check, Oct 2026: IPv4 was closed as meant, and IPv6
   accepted everything.
2. The same, 23 Dec 2026: the hosting plan ended on a release day, and the site was
   down for over seven hours. Three days later the domain was parked for an unpaid
   renewal, for about 100 minutes. The outside watcher sent nothing (why isn't
   known). A smoke test from another network found it, by chance.
