# One backup job for a server

`server-backup/` copies every database of a server each night, proves each copy,
keeps it 14 days and stores it outside, encrypted and locked. Why one job:
`decisions/ADR-0003-one-backup-job-for-a-server.md`.

## The choices, and what each costs
- **A copy counts only once restored,** with every table and row. A database that
  fails this gets no new copy, and is told each night.
- **The check has no power,** since restoring a copy runs its project's code.[1] It
  needs Postgres 16 or later; three things fail it (What an email means).
- **Nobody can change or delete an outside copy while its lock lasts,** the owner and
  a thief with their login included. So deleted data lives on until the copies
  run out. The days: `server-backup/setup.py`.
- **The server's key only adds copies.** It can also hide one, and no narrower
  key exists[2] (Fetching a copy from the store).
- **One key opens every copy,** and only the owner has it, in a password manager
  and on paper. Lose it, and all are lost.
- **Limits.** A copy has 10 minutes,[3] and 5 GB: the most the store takes in one
  upload, held in memory. Past either it fails.

## A new project
Its database is copied from the next night. Its own part:
1. Its privacy page names the company that stores the copies, the country, and the
   days until deleted data has left them, not fewer than `setup.py` makes them.
2. A release that changes the database first runs
   `server-backup before-release <database>`, and stops if that fails.

## A new server
1. **Two accounts,** with two-step sign-in. The store, Backblaze B2, in the region the
   privacy pages name. The watcher, healthchecks.io: a check for the night (cron
   `30 2 * * *` in Asia/Kolkata, two hours' grace) and one for the practice (every 183
   days). Turn on the account's daily reminder: without it a check that stays down
   emails once.
2. **The job.** Copy the folder `server-backup/` to the server and run its
   `install.sh` as root.
3. **The store.** The owner runs `server-backup/setup.py` in a terminal of their own
   computer, with a root login to the server. Check the region it prints. It
   makes a new opening key unless `~/server-backup-key.txt` is there: for two
   servers to share one, put the saved key there first.
4. **A first run:** `systemctl start server-backup`, then
   `journalctl -t server-backup`: every database is `proved` and `stored`. Then
   `systemctl enable --now server-backup.timer`.
5. **The alerts:** `server-backup-tell night fail` must bring an email. Send
   `server-backup-tell night` and `server-backup-tell practice` (a check never signalled
   stays silent). Shorten both checks' times to minutes, send both,[5] wait
   until both email. Put the times back, send both.
6. **The first practice:** `server-backup/practice.sh`, below.

## Leaving a database out
`LEAVE_OUT="one two"` in `/etc/server-backup/settings`, for a project with its own
job or gone on purpose. All its server copies then run out.

## A restore
Fix forward first: a restore loses everything since the copy.

**On the same server.** Stop the app. Then, as root, both the database and its
owner's login being `app`:
```
cd /; ls /root/server-backups/app
runuser -u postgres -- psql -c 'alter database app rename to app_damaged'
runuser -u postgres -- createdb -O app app
pg_restore --exit-on-error --no-owner --no-privileges -h localhost -U app -d app <copy>
```
- As that login, never as `postgres`: the copy's code would have all power.[1]
- A copy holds no login, password or database grant.
- Before the app starts, end what waits in the copy, or it happens twice: messages to
  send, old sign-ins. Then redo by hand what was done since: people switched off,
  data deleted. Each project keeps that list.
- Leave `app_damaged` out, or it is copied too.

**On a new server.** Install Postgres, the same version or later, and make the
project's login. Fetch the copy, and open it on your own computer: the key never goes
to a server.
```
age -d -i <key file> <copy>.dump.age | ssh <server> 'umask 077; cat > /root/<copy>.dump'
```
Go on from `createdb`, delete that file, and set the backups up again (A new
server). Rehearse it: `practices/rebuild-rehearsal.md`.

## Fetching a copy from the store
The store's website gives one too (Browse Files), named `<database>_<file name>`: take
`<database>_` off, as `practice.sh` and the night's log go without it. A copy someone
may have hidden needs the way below.

On the store's website make a key that only reads this bucket, and delete it
afterwards. Then, with the store's own tool, its login kept in memory:
```
export B2_ACCOUNT_INFO=/dev/shm/b2-login
b2 account authorize
b2 ls --versions --long -r b2://<bucket>/<database>/
b2 file download b2id://<file id> <name>.dump.age
rm /dev/shm/b2-login
```
**Never leave out `--versions`,** or hidden copies are not listed. An `upload` is a
copy, a `hide` only a mark on it. A thief on the server can hide a copy,
or upload another under its name that your key opens too. The original stays below
both until its lock ends:
- of each name take the oldest `upload`: its time, in UTC as in the name, is minutes
  after the name's;
- a `hide` before the days `setup.py` sets, or an upload at another time, means that
  someone has the server's key (two uploads minutes apart are only a second try).
  Take a night from before that, and delete `server-backup-add-only` on the website.

## The practice
Every six months the watcher emails that one is due.
1. Fetch last night's copy of any project.
2. Try the password manager's key:
   `(umask 077; read -rsp 'The key: ' k; printf '%s\n' "$k" > /dev/shm/key)`, then paste
   its line and press Enter. Nothing is shown.
3. `server-backup/practice.sh <copy> /dev/shm/key <server>` restores it in memory,
   with no network, prints its tables and rows, and the command for the night's line.
   Say yes only if they match: it then tells the watcher.
4. `rm /dev/shm/key`, delete the copy, and record date, file and counts in the
   project's deployment page.

## What an email means
On the server: `journalctl -t server-backup -n 50`.

| The log says | Do |
|---|---|
| nothing that night | Server or timer off: `systemctl list-timers server-backup.timer` |
| `did not get the signal` | The copies are good; the watcher was not reached, or forgot the check |
| `not stored, try 5 of 5` | The line says why. The server's copy is good |
| `no longer there` | Bring the database back, or leave it out by name |
| `stopped at: the extension` | Only a superuser may load it.[4] Do without it, or, if you trust its code, add `trusted = true` to `/usr/share/postgresql/<version>/extension/<name>.control`, again after each upgrade |
| `does not restore`, anything else | The project's own code fails in an index or a check, often by naming a table without its schema[4] |
| `has 40 rows, its copy 4` | If it comes back: forced row-level security.[4] `alter table … no force row level security`, the app signing in as another login than the owner |
| `given up` | Stuck, or too large |

Once mended: `systemctl start server-backup`: only the service tells of a failure.

## Where these rules came from
1. The food business's app, 25 Dec 2026: the check first ran as the superuser. Code
   planted in a test copy made itself a superuser, and again when only the live rows were
   counted with `count(*)`, which runs code kept in an index.
2. The same, 26 Dec 2026: the store's page on keys says that the right to add a file is
   also the right to hide one. Accepted, since the lock holds and the versions show it.
3. The same, 25 Dec 2026: a copy's code can hold a table and never end. The clean-up
   then waited for ever too, until it ended those sessions first.
4. The same, 26 Dec 2026: each tried in a throwaway Postgres 16, the failure and the
   way out. The job names an extension only if the server has it: planted code had put a
   row into the log in words like Postgres's own.
5. The health app, 26 Dec 2026: with the times cut and nothing sent, no email came. If
   new times make a check late at once, healthchecks.io marks it down as they are saved
   and tells nobody (its `update_timeout`). It must go late by itself.
