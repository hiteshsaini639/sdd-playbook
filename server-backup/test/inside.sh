#!/bin/bash
# The cases themselves, as root inside the container test.sh starts.
set -u
failed=0
copies=/root/server-backups
# Not /tmp itself: root may not write there to a file of another user's.
mkdir -m 777 /tmp/work
mkdir /tmp/shim
export PATH=/tmp/shim:$PATH

fail() { echo "$*"; return 1; }
as() { runuser -u "$1" -- "${@:2}"; }
sql() { as postgres psql -XqAt -v ON_ERROR_STOP=1 -d "$1" -c "$2"; }
drop() { local db; for db; do as postgres dropdb --force "$db"; done; }
kept() { ls -1 "$copies/$1" 2>/dev/null | wc -l; }
newest() { ls -1 "$copies/$1"/*.dump | tail -1; }
leave_out() { printf 'LEAVE_OUT="%s"\n' "$1" > /etc/server-backup/settings; }
# pg_dump becomes these lines, the real one being /usr/bin/pg_dump. "$3" is the database.
dump_becomes() { printf '#!/bin/bash\n%s\n' "$1" > /tmp/shim/pg_dump; chmod 755 /tmp/shim/pg_dump; }
fails() {  # <what is wrong> <command>...: it must fail
  ! "${@:2}" >/tmp/work/out 2>&1 || { cat /tmp/work/out; fail "it passed: $1"; }
}
until_there() { local _; for _ in $(seq 100); do [ -e "$1" ] && return; sleep 0.05; done; fail "never came: $1"; }

check() {  # one case, from a clean start whatever the last one left, and nothing of the check's left after it
  local out
  as postgres psql -XqAt >/dev/null <<'SQL'
update pg_database set datistemplate = false where datname = 'server_backup_check';
select format('drop database %I with (force)', datname) from pg_database
where datname not in ('north', 'south', 'postgres', 'template0', 'template1') \gexec
\c north
delete from photos where id > 100;
\c south
delete from photos where id > 100;
SQL
  rm -rf /root/server-backups /tmp/shim/* /tmp/work/*; leave_out ''
  if out=$("$1" 2>&1 && nothing_left 2>&1); then echo "ok   $1"
  else echo "FAIL $1"; printf '%s\n' "$out" | tail -25 | sed 's/^/     /'; failed=1; fi
}
nothing_left() {
  [ "$(sql postgres "select count(*) from pg_database where datname = 'server_backup_check'")" = 0 ] || fail "the check's database was left" || return 1
  [ -z "$(find $copies -name '.*' -type f)" ] || fail "an unproved copy was left"
}

the_timer_is_for_half_past_two_in_india_and_catches_up() {
  local units=/etc/systemd/system when base zone run
  systemd-analyze verify $units/server-backup.timer $units/server-backup.service || return 1
  when=$(sed -n 's/^OnCalendar=//p' $units/server-backup.timer)
  for base in 2026-01-10 2026-07-10; do for zone in UTC Europe/London; do
    TZ=$zone systemd-analyze calendar --base-time="$base 12:00:00 UTC" "$when" | grep -q "$base 21:00:00 UTC" || fail "$when is not 02:30 in India" || return 1
  done; done
  grep -qx 'Persistent=true' $units/server-backup.timer || fail "a missed night is not caught up" || return 1
  [ -x "$(sed -n 's/^ExecStart=//p' $units/server-backup.service)" ] || fail "the service runs nothing" || return 1
  # After a restart the job can start before Postgres answers.
  pg_ctlcluster 16 main stop
  server-backup & run=$!
  sleep 1; pg_ctlcluster 16 main start
  wait $run || fail "it did not wait for Postgres" || return 1
  [ "$(kept north)" = 1 ]
}

EVERYTHING="select count(*), md5(string_agg(p::text, '' order by id)) from people p
  union all select count(*), md5(string_agg(p::text, '' order by id)) from photos p
  union all select count(*), md5(string_agg(v::text, '' order by at)) from \"Visits, all\" v"
a_copy_holds_every_table() {
  local db
  server-backup || return 1
  for db in north south; do
    [ "$(kept $db)" = 1 ] || fail "$db has $(kept $db) copies" || return 1
    [ "$(stat -c '%a %U' "$(newest $db)") $(stat -c %a $copies/$db)" = '600 root 700' ] || fail "others can read $db's" || return 1
    as postgres createdb reopened && as postgres pg_restore -d reopened < "$(newest $db)" || return 1
    [ "$(sql reopened "$EVERYTHING")" = "$(sql $db "$EVERYTHING")" ] || fail "$db came back different" || return 1
    drop reopened
  done
}

a_bad_copy_is_not_kept_and_a_good_one_is() {
  local later='/usr/bin/pg_dump "$@" || exit; psql -Xqd "$3" -c "insert into photos (id) select generate_series(101, 100 + %d)"'
  bad() {
    dump_becomes "$2"
    fails "$1" server-backup before-release north || return 1
    [ "$(kept north)" = 0 ] || fail "kept: $1" || return 1
    nothing_left
  }
  bad 'a table is missing' 'exec /usr/bin/pg_dump "$@" -T people' && grep -q people /tmp/work/out || return 1
  bad 'the end is cut off' '/usr/bin/pg_dump "$@" | head -c -300' || return 1
  bad '6 rows are missing' "$(printf "$later" 6)" && grep -q photos /tmp/work/out || return 1
  sql north 'delete from photos where id > 100'
  as postgres createdb few && sql few 'create table t (id int); insert into t values (1), (2)'
  dump_becomes 'exec /usr/bin/pg_dump "$@" --exclude-table-data=t'
  fails 'no row at all' server-backup before-release few || return 1
  drop few

  # What a run left when the power went is no trouble to the next.
  as postgres createdb -O server_backup_check server_backup_check
  touch $copies/north/.north-20260101T000000Z.part
  dump_becomes "$(printf "$later" 5)"
  server-backup || fail "5 rows added meanwhile are no failure" || return 1
  [ "$(kept north) $(kept south)" = '1 1' ]
}

an_empty_database_passes() {
  as postgres createdb bare; as postgres createdb new; sql new 'create table t (id int)'
  server-backup || return 1
  [ "$(kept bare) $(kept new)" = '1 1' ]
}

copies_go_after_14_days_but_never_the_newest() {
  # Copies made so many days ago, each an hour short of the full day.
  old() { local n; mkdir -p $copies/$1; for n in "${@:2}"; do touch "$copies/$1/$1-$(date -u -d "$n days ago 1 hour" +%Y%m%dT%H%M%SZ)${suffix-}.dump"; done; }
  old north $(seq 20); suffix=-before-release old north 2 17
  touch $copies/north/a-note
  touch -d '40 days ago' $copies/north/*  # only the time in the name counts
  old gone 1 20; old left 20
  leave_out 'gone left'
  server-backup || return 1
  [ "$(find $copies/north -name '*.dump' ! -name '*-before-release*' | wc -l)" = 15 ] || fail "north: $(ls $copies/north)" || return 1
  [ "$(ls $copies/north | grep -c before-release)" = 1 ] && [ -e $copies/north/a-note ] || fail "north: $(ls $copies/north)" || return 1
  [ "$(kept gone) $(kept left)" = '1 0' ] || fail "left out by name: $(kept gone) $(kept left)" || return 1

  # South's only copy is 20 days old, and tonight's fails.
  rm -f /root/server-backups/south/*; old south 20
  dump_becomes '[ "$3" != south ] && exec /usr/bin/pg_dump "$@"'
  fails 'south is not copied' server-backup || return 1
  [ "$(kept south)" = 1 ] || fail "south has $(kept south) copies"
}

a_release_waits_for_the_copy_at_work() {
  local ended=0
  release_waits || ended=1
  touch /tmp/work/go; wait  # or the lock is still held in the next case
  return $ended
}
release_waits() {
  local night release
  # The night's first dump stands still until it is let go, or for 10 seconds.
  dump_becomes 'echo "$3" >> /tmp/work/dumps
[ -e /tmp/work/go ] || { touch /tmp/work/started; for _ in $(seq 200); do [ -e /tmp/work/go ] && break; sleep 0.05; done; }
exec /usr/bin/pg_dump "$@"'
  printf '#!/bin/bash\necho "$*" >> /tmp/work/waits\nexec /usr/bin/flock "$@"\n' > /tmp/shim/flock; chmod 755 /tmp/shim/flock
  server-backup >/tmp/work/night 2>&1 & night=$!
  until_there /tmp/work/started || return 1
  server-backup before-release south >/tmp/work/release 2>&1 & release=$!
  SERVER_BACKUP_WAIT=1 fails 'it did not stop waiting' server-backup before-release south || return 1
  [ "$(cat /tmp/work/dumps)" = north ] || fail "two copies at once" || return 1
  touch /tmp/work/go
  wait $release || { cat /tmp/work/release; return 1; }
  wait $night || { cat /tmp/work/night; return 1; }
  [ "$(ls $copies/south | grep -c before-release) $(kept north) $(kept south)" = '1 1 2' ] || fail "$(ls $copies/*)" || return 1
  grep -q -- '-w 600 ' /tmp/work/waits || fail "it does not wait 10 minutes"
}

a_databases_own_code_has_no_power_in_the_check() {
  local ends=0
  useradd --system project; as postgres createuser project; as postgres createdb -O project hostile
  as project psql -Xq -v ON_ERROR_STOP=1 -d hostile < /src/test/hostile.sql || return 1
  server-backup || ends=1
  [ "$(sql postgres "select rolpassword is not null from pg_authid where rolname = 'server_backup_check'")" = t ] || fail "the planted code never ran" || return 1
  [ "$(sql postgres "select string_agg(rolname, ' ') from pg_roles where rolsuper")" = postgres ] || fail "it made a superuser" || return 1
  [ ! -e /tmp/work/planted ] || fail "it ran a program as Postgres" || return 1
  [ "$(sql postgres "select pg_has_role('project', 'server_backup_check', 'member')")" = f ] || fail "it was given the check's role" || return 1
  ! PGPASSWORD=planted psql -Xqh localhost -U server_backup_check -d postgres -c '' 2>/tmp/work/out || fail "the password it set opens the check's role" || return 1
  grep -q 'password authentication failed' /tmp/work/out || { cat /tmp/work/out; return 1; }
  [ "$ends $(kept hostile) $(kept north) $(kept south)" = '0 1 1 1' ] || fail "it stopped a copy" || return 1

  # Code that makes the restore fail costs its own database the copy, and the row it stopped at is in no log.
  as project psql -Xq -d hostile -c "create function public.loud(text) returns boolean language plpgsql as
    \$\$ begin if current_user <> 'project' then raise exception 'loud'; end if; return true; end \$\$;
    create table public.names (name text check (public.loud(name))); insert into public.names values ('Test Person')"
  : > "$log"
  fails 'hostile did not restore' server-backup || return 1
  grep -qx 'FAILED: hostile' /tmp/work/out && grep -q 'the rows of "names"' /tmp/work/out || { cat /tmp/work/out; return 1; }
  ! grep -h 'Test Person' /tmp/work/out "$log" || fail "a row is in a log" || return 1
  [ "$(kept hostile) $(kept north) $(kept south)" = '1 2 2' ]
}

an_odd_database_name_fails_and_is_told() {
  as postgres createdb 'x; touch /tmp/work/ran'; as postgres createdb $'two\nlines'; as postgres createdb odd.name
  leave_out odd.name
  fails 'two were not copied' server-backup || return 1
  grep -qxF 'FAILED: "two\nlines" "x; touch /tmp/work/ran"' /tmp/work/out || { cat /tmp/work/out; return 1; }
  [ "$(ls $copies | xargs) $(kept north) $(kept south)" = 'north south 1 1' ] && [ ! -e /tmp/work/ran ] || fail "$(ls $copies)" || return 1
  fails 'an odd name before a release' server-backup before-release ../north || return 1
  drop 'x; touch /tmp/work/ran' $'two\nlines'
  server-backup || fail "the one left out by name was not left out"
}

# Debian's own cluster, which a server's is: its pg_hba.conf lets a system user sign in as the role of its name.
pg_createcluster 16 main -o fsync=off --start >/dev/null || exit 2
log=$(ls /var/log/postgresql/*.log)
for db in north south; do
  as postgres createdb $db
  sql $db "create table people (id int primary key, name text); insert into people select n, 'Test Person' from generate_series(1, 40) n;
           create table photos (id int, picture bytea); insert into photos select n, sha512(n::text::bytea) from generate_series(1, 9) n;
           create table \"Visits, all\" (at timestamptz) partition by range (at);
           create table visits_2026 partition of \"Visits, all\" for values from ('2026-01-01') to ('2027-01-01');
           insert into \"Visits, all\" select '2026-01-01'::timestamptz + n * interval '1 day' from generate_series(1, 25) n" || exit 2
done
printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/systemctl; chmod +x /usr/local/bin/systemctl # no systemd runs here
bash /src/install.sh && bash /src/install.sh || mkdir -p /etc/server-backup

check the_timer_is_for_half_past_two_in_india_and_catches_up
check a_copy_holds_every_table
check a_bad_copy_is_not_kept_and_a_good_one_is
check an_empty_database_passes
check copies_go_after_14_days_but_never_the_newest
check a_release_waits_for_the_copy_at_work
check a_databases_own_code_has_no_power_in_the_check
check an_odd_database_name_fails_and_is_told
exit $failed
