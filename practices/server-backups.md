# One backup job for a server

`server-backup/` copies every database of a server each night, proves each copy,
keeps it there for 14 days and stores it outside, encrypted and locked. Why one
job for all: `decisions/ADR-0003-one-backup-job-for-a-server.md`.

## The choices, and what each costs
- **A copy counts only once it was restored,** with every table and row. A
  database the check cannot restore gets no new copy, and is told each night.
- **The check has no power.** A copy holds its project's own code, and restoring
  runs it.[1] It needs Postgres 16 or later, and three things fail it (What an email
  means).
- **Nobody can change or delete an outside copy while its lock lasts,** the owner and
  a thief with their login included. So what a person had deleted lives on until the
  copies run out. The days: `server-backup/setup.py`.
- **The server's key only adds copies.** It cannot read, list, change or delete
  one. It can hide one, and no narrower key exists[2] (Fetching a copy from the store).
- **One key opens every copy,** and only the owner has it, in a password manager
  and on paper. Lose it, and all of them are lost.
- **Limits.** A copy has 10 minutes,[3] and 5 GB: the most the store takes in one
  upload, held in the server's memory. Past either it fails and is told.

## A new project
Its database is copied from the next night, with nothing set up. Its own part:
1. Its privacy page names the company that stores the copies, the country, and the
   days until deleted data has left them, not fewer than `setup.py` makes them.
2. If its releases change the database, its deploy script first runs
   `server-backup before-release <database>`, and stops when that fails.

## A new server
1. **Two accounts,** with two-step sign-in. The store, Backblaze B2, in the region the
   privacy pages name. The watcher, healthchecks.io: a check for the night (cron
   `30 2 * * *` in Asia/Kolkata, two hours' grace) and one for the practice (every 183
   days). Turn on the account's daily reminder: without it a check that stays down
   emails once.
2. **The job.** Copy the folder `server-backup/` to the server and run its
   `install.sh` as root.
3. **The store.** The owner runs `server-backup/setup.py` in a terminal of their own
   computer, with a root login to the server. It prints the region: the right one? It
   makes a new opening key unless `~/server-backup-key.txt` is there: for
   one key to serve two servers, put the saved key there first.
4. **A first run:** `systemctl start server-backup`, then
   `journalctl -u server-backup`: every database is `proved` and `stored`. Then
   `systemctl enable --now server-backup.timer`.
5. **The alert:** `server-backup-tell night fail` must bring an email.
6. **The first practice:** `server-backup/practice.sh`, below.

## Leaving a database out
`LEAVE_OUT="one two"` in `/etc/server-backup/settings`: for a project with its own
job, or one gone on purpose. Its copies on the server then run out, the newest too.

## A restore
A forward fix comes first: a restore loses everything since the copy.

**On the same server.** Stop the app. Then, as root, both the database and its
owner's login being `app`:
```
cd /; ls /root/server-backups/app
runuser -u postgres -- psql -c 'alter database app rename to app_damaged'
runuser -u postgres -- createdb -O app app
pg_restore --exit-on-error --no-owner --no-privileges -h localhost -U app -d app <copy>
```
- As that login, never as `postgres`: the copy's code would have all power.[1]
- A copy holds no login, password or grant on the database itself.
- Before the app starts, end what waits in the copy, or it happens twice: messages to
  send, old sign-ins. Then repeat by hand what was done since: people switched off,
  data deleted. Each project keeps its own list.
- Leave `app_damaged` out by name, or it is copied each night too.

**On a new server.** Install Postgres, the same version or later, and make the
project's login. Fetch the copy, and open it on your own computer: the key never goes
to a server.
```
age -d -i <key file> <copy>.dump.age | ssh <server> 'umask 077; cat > /root/<copy>.dump'
```
Go on from `createdb` above, delete that file, and set the backups up again (A new
server). Rehearse the whole: `practices/rebuild-rehearsal.md`.

## Fetching a copy from the store
On the store's website make a key that only reads this bucket, and delete it
afterwards. Then, with the store's own tool, its login kept in memory:
```
export B2_ACCOUNT_INFO=/dev/shm/b2-login
b2 account authorize
b2 ls --versions --long -r b2://<bucket>/<database>/
b2 file download b2id://<file id> <name>.dump.age
rm /dev/shm/b2-login
```
**Never leave out `--versions`:** without it a hidden copy is not in the list. An
`upload` is a copy, a `hide` only a mark on it. A thief on the server can hide a copy,
or upload another under its name that your key opens too. The original stays below
both until its lock ends:
- of each name take the oldest `upload`: its time, in UTC as in the name, is minutes
  after the name's;
- a `hide` before the days `setup.py` sets, or an upload at another time, means that
  someone has the server's key. (Two uploads minutes apart are only a second try.)
  Take a night from before that, and delete `server-backup-add-only` on the website.

## The practice
Every six months the watcher emails that one is due.
1. Fetch last night's copy of any project.
2. Take the key from the password manager, to try the saved one:
   `(umask 077; cat > /dev/shm/key)`, paste its line, Enter, Ctrl-D.
3. `server-backup/practice.sh <copy> /dev/shm/key <server>` restores it in memory,
   with no network, prints its tables and rows, and gives the command for the night's
   own line. Say yes only if they are the same: it then tells the watcher.
4. `rm /dev/shm/key`, delete the copy, and record date, file and counts in the
   project's deployment page.

## What an email means
On the server: `journalctl -u server-backup -n 50`.

| The log says | Do |
|---|---|
| nothing that night | The server or the timer was off: `systemctl list-timers server-backup.timer` |
| `did not get the signal` | The copies are good, the watcher was not reached |
| `not stored, try 5 of 5` | The line says why. The copy on the server is good |
| `no longer there` | Bring the database back, or leave it out by name |
| `stopped at: the extension` | Only a superuser may load it.[4] Do without it, or, if you trust its code, add `trusted = true` to `/usr/share/postgresql/<version>/extension/<name>.control`, again after each upgrade |
| `does not restore`, anything else | The project's own code fails in an index or a check, often by naming a table without its schema[4] |
| `has 40 rows, its copy 4` | If it comes back: forced row-level security.[4] `alter table … no force row level security`, the app signing in as another login than the owner |
| `given up` | Stuck, or too large |

Once mended: `systemctl start server-backup`, not the bare command: only the service
tells of a failure.

## Where these rules came from
1. The food business's app, 25 Dec 2026: the check first ran as the superuser, as an
   older project's script did. Code planted in a test copy made itself a superuser, and
   again when only the live rows were counted with `count(*)`, which runs code kept in
   an index.
2. The same, 26 Dec 2026: the store's page on keys says that the right to add a file is
   also the right to hide one. Accepted, since the lock holds and the versions show it.
3. The same, 25 Dec 2026: a copy's code can hold a table and never end. The clean-up
   then waited for ever too, until it ended those sessions first.
4. The same, 26 Dec 2026: each tried in a throwaway Postgres 16, the failure and the
   way out. The job names an extension only if the server has it: planted code had put a
   row into the log in words like Postgres's own.
