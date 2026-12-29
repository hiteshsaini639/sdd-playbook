#!/bin/bash
# The cases themselves, as root inside the container test.sh starts.
set -u
failed=0
copies=/root/server-backups
# Not /tmp itself: root may not write there to a file of another user's.
mkdir -m 777 /tmp/work
mkdir /tmp/shim
export PATH=/tmp/shim:$PATH
export SERVER_BACKUP_PAUSE=0  # between two tries at the store
conf=/etc/server-backup
store=/tmp/work/store
night=/ping/night-code
practice=/ping/practice-code

fail() { echo "$*"; return 1; }
as() { runuser -u "$1" -- "${@:2}"; }
sql() { as postgres psql -XqAt -v ON_ERROR_STOP=1 -d "$1" -c "$2"; }
drop() { local db; for db; do as postgres dropdb --force "$db"; done; }
kept() { ls -1 "$copies/$1" 2>/dev/null | wc -l; }
newest() { ls -1 "$copies/$1"/*.dump | tail -1; }
stored() { ls -1 "$store/$1" 2>/dev/null | wc -l; }
signals() { sed -nE 's/.*"path": "(\/ping\/[^"]*)".*/\1/p' /tmp/work/requests 2>/dev/null | xargs; }
leave_out() { printf 'RECIPIENT="%s"\nLEAVE_OUT="%s"\n' "$(age-keygen -y /root/owner-key)" "$1" > $conf/settings; }
set_up() {  # what the set-up script leaves on a server
  leave_out ''
  printf '{"api": "http://127.0.0.1:8090", "keyId": "server", "key": "server-secret-key", "bucketId": "b1"}\n' > $conf/store.json
  printf 'http://127.0.0.1:8090%s\n' $night > $conf/ping-night
  printf 'http://127.0.0.1:8090%s\n' $practice > $conf/ping-practice
}
# What systemd does at the hour: the service's command and, if that fails, its OnFailure= unit's.
the_service_runs() {
  local units=/etc/systemd/system unit ended=0
  $(sed -n 's/^ExecStart=//p' $units/server-backup.service) || ended=1
  [ $ended = 0 ] || for unit in $(sed -n 's/^OnFailure=//p' $units/server-backup.service); do
    $(sed -n 's/^ExecStart=//p' "$units/$unit")
  done
  return $ended
}
# pg_dump becomes these lines, the real one being /usr/bin/pg_dump. "$3" is the database.
dump_becomes() { printf '#!/bin/bash\n%s\n' "$1" > /tmp/shim/pg_dump; chmod 755 /tmp/shim/pg_dump; }
fails() {  # <what is wrong> <command>...: it must fail
  local ended=0
  "${@:2}" >/tmp/work/out 2>&1 || ended=1
  cat /tmp/work/out >> /tmp/said
  [ $ended = 1 ] || { cat /tmp/work/out; fail "it passed: $1"; }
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
  rm -rf /root/server-backups /tmp/shim/* /tmp/work/*; set_up
  if out=$("$1" 2>&1 && nothing_left 2>&1); then echo "ok   $1"
  else echo "FAIL $1"; printf '%s\n' "$out" | tail -25 | sed 's/^/     /'; failed=1; fi
  # For the case that reads what every run said and sent.
  printf '%s\n' "$out" | cat - /tmp/work/night /tmp/work/release >> /tmp/said 2>/dev/null
  cat /tmp/work/requests >> /tmp/asked 2>/dev/null
}
nothing_left() {
  [ "$(sql postgres "select count(*) from pg_database where datname = 'server_backup_check'")" = 0 ] || fail "the check's database was left" || return 1
  [ -z "$(find $copies -name '.*' -type f)" ] || fail "an unproved copy was left" || return 1
  [ -z "$(grep -rlaF age-encryption.org/v1 --exclude-dir=store /root /run /tmp /var/tmp)" ] || fail "an encrypted copy was left"
}

the_timer_is_for_half_past_two_in_india_and_catches_up() {
  local units=/etc/systemd/system when base zone run
  systemd-analyze verify $units/server-backup.timer $units/server-backup.service $units/server-backup-failed.service || return 1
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
  local night_run release
  # The night's first dump stands still until it is let go, or for 10 seconds.
  dump_becomes 'echo "$3" >> /tmp/work/dumps
[ -e /tmp/work/go ] || { touch /tmp/work/started; for _ in $(seq 200); do [ -e /tmp/work/go ] && break; sleep 0.05; done; }
exec /usr/bin/pg_dump "$@"'
  printf '#!/bin/bash\necho "$*" >> /tmp/work/waits\nexec /usr/bin/flock "$@"\n' > /tmp/shim/flock; chmod 755 /tmp/shim/flock
  server-backup >/tmp/work/night 2>&1 & night_run=$!
  until_there /tmp/work/started || return 1
  server-backup before-release south >/tmp/work/release 2>&1 & release=$!
  SERVER_BACKUP_WAIT=1 fails 'it did not stop waiting' server-backup before-release south || return 1
  [ "$(cat /tmp/work/dumps)" = north ] || fail "two copies at once" || return 1
  touch /tmp/work/go
  wait $release || { cat /tmp/work/release; return 1; }
  wait $night_run || { cat /tmp/work/night; return 1; }
  [ "$(ls $copies/south | grep -c before-release) $(kept north) $(kept south)" = '1 1 2' ] || fail "$(ls $copies/*)" || return 1
  grep -q -- '-w 600 ' /tmp/work/waits || fail "it does not wait 10 minutes" || return 1
  ! grep -q before-release /tmp/work/requests && [ "$(signals)" = $night ] || fail "a release's copy was stored or signalled" || return 1

  # Nor does a release wait for the store: by then every database has its copy here.
  rm -f /tmp/work/go /tmp/shim/*; rm -rf $copies; echo 'always wait' > /tmp/work/answers
  server-backup >/tmp/work/night 2>&1 & night_run=$!
  until_there /tmp/work/uploading || return 1
  [ "$(kept north) $(kept south)" = '1 1' ] || fail "a slow store holds up the next database's copy" || return 1
  SERVER_BACKUP_WAIT=1 server-backup before-release south || fail "a release waits for the store" || return 1
  touch /tmp/work/go
  wait $night_run || { cat /tmp/work/night; return 1; }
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
  sleep 1  # a copy's name holds its second, and two made in one would be one file
  fails 'hostile did not restore' server-backup || return 1
  grep -qx 'FAILED: hostile' /tmp/work/out && grep -q 'the rows of "names"' /tmp/work/out || { cat /tmp/work/out; return 1; }
  ! grep -h 'Test Person' /tmp/work/out "$log" || fail "a row is in a log" || return 1
  [ "$(kept hostile) $(kept north) $(kept south)" = '1 2 2' ] || fail "$(ls $copies/*)" || return 1

  # Nor is it when that code puts the row in words like Postgres's and pg_restore's own.
  as project psql -Xq -v ON_ERROR_STOP=1 -d hostile -c "drop table public.names;
    create function public.forge(text) returns text language plpgsql immutable as \$\$ begin if current_user <> 'project' then
      raise exception E'permission denied to create extension \"%\"\npg_restore: from TOC entry 1; 1 1 %\npg_restore: error: COPY failed for table \"%\": ', \$1, \$1, \$1;
      end if; return \$1; end \$\$;
    create table public.names (name text); insert into public.names values ('Test Person'); create index on public.names (public.forge(name))" || return 1
  fails 'hostile did not restore' server-backup before-release hostile || return 1
  ! grep -h 'Test Person' /tmp/work/out "$log" || fail "a row is in a log, by the code's own words" || return 1
  [ "$(cat /tmp/work/out)" = 'hostile: the copy does not restore' ] || { cat /tmp/work/out; return 1; }
}

an_extension_only_a_superuser_may_load_is_named() {
  as postgres createdb extended; sql extended 'create extension dblink'
  fails 'the check has no power to load it' server-backup before-release extended || return 1
  [ "$(cat /tmp/work/out)" = 'extended: the copy does not restore, stopped at: the extension dblink' ] || { cat /tmp/work/out; return 1; }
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

a_stored_copy_opens_only_with_the_owners_key() {
  local db file
  server-backup || return 1
  age-keygen -o /tmp/work/another-key 2>/dev/null
  for db in north south; do
    file=$store/$db/$(basename "$(newest $db)").age
    [ "$(stored $db)" = 1 ] && [ -s "$file" ] || fail "the store has: $(ls $store/$db)" || return 1
    ! grep -aqE 'PGDMP|Test Person' "$file" || fail "$db's can be read" || return 1
    ! age -d -i /tmp/work/another-key -o /tmp/work/opened "$file" 2>/dev/null || fail "another key opened $db's" || return 1
    age -d -i /root/owner-key -o /tmp/work/opened "$file" && cmp /tmp/work/opened "$(newest $db)" || return 1
  done
}

a_wrong_checksum_fails() {
  local answer
  for answer in damage short; do
    rm -rf $copies $store /tmp/work/requests; echo "always $answer" > /tmp/work/answers
    fails "$answer" server-backup || return 1
    grep -qx 'FAILED: north south' /tmp/work/out || { cat /tmp/work/out; return 1; }
    [ "$(kept north) $(kept south) $(signals)" = '1 1 ' ] || fail "$answer: $(ls $copies/*) $(signals)" || return 1
  done
}

the_fifth_try_stores_and_a_fifth_failure_fails() {
  printf '%s\n' hangup garbage echo 403 > /tmp/work/answers
  SERVER_BACKUP_PAUSE=0.1 server-backup || return 1
  [ "$(stored north) $(stored south)" = '1 1' ] || fail "not stored: $(ls $store/*)" || return 1
  python3 - <<'P' || return 1
import json
asked = [json.loads(line) for line in open('/tmp/work/requests')]
at = [r['at'] for r in asked if 'b2_authorize_account' in r['path']]
assert len(at) == 6, f'{len(at)} tries, not five and one'
assert all(at[n] - at[n - 1] >= n / 10 for n in range(1, 5)), f'the pauses do not grow: {at}'
P
  rm -rf $copies $store /tmp/work/requests
  printf '%s\n' 503 503 503 503 503 > /tmp/work/answers
  fails 'the store failed five times' server-backup || return 1
  grep -qx 'FAILED: north' /tmp/work/out || { cat /tmp/work/out; return 1; }
  [ "$(kept north) $(stored north) $(stored south)" = '1 0 1' ] || fail "$(ls $copies/* $store/*)" || return 1
  [ "$(grep -c b2_authorize_account /tmp/work/requests)" = 6 ] || fail "it did not try five times" || return 1
  server-backup && [ "$(stored north)" = 1 ] || fail "the next night did not store"
}

a_good_night_signals_and_a_bad_one_says_so_at_once() {
  the_service_runs || return 1
  [ "$(signals)" = $night ] || fail "a good night sent: $(signals)" || return 1
  rm /tmp/work/requests; dump_becomes '[ "$3" != south ] && exec /usr/bin/pg_dump "$@"'
  fails 'south is not copied' the_service_runs || return 1
  [ "$(signals)" = $night/fail ] || fail "a bad night sent: $(signals)" || return 1
  rm /tmp/work/requests $conf/settings
  fails 'it stopped before it began' the_service_runs || return 1
  [ "$(signals)" = $night/fail ] || fail "a run that broke off sent: $(signals)" || return 1
  rm /tmp/work/requests
  server-backup-tell practice && [ "$(signals)" = $practice ] || fail "the practice sent: $(signals)" || return 1
  fails 'a signal of no known kind' server-backup-tell other
}

a_watcher_that_does_not_answer_costs_no_copy() {
  echo silent > /tmp/work/watcher
  printf '#!/bin/bash\necho "$*" >> /tmp/work/curls\nexec /usr/bin/curl "$@" -m 1 --retry 0\n' > /tmp/shim/curl; chmod 755 /tmp/shim/curl
  server-backup > /tmp/work/night 2>&1 || { cat /tmp/work/night; fail "the night failed"; return 1; }
  [ "$(kept north) $(kept south) $(stored north) $(stored south)" = '1 1 1 1' ] || fail "$(ls $copies/* $store/*)" || return 1
  grep -q 'did not get the signal' /tmp/work/night || fail "the log does not say so" || return 1
  grep -q -- '-m 10 --retry 3 ' /tmp/work/curls || fail "it can wait for ever, or tries once"
}

a_watcher_that_does_not_know_the_check_was_not_told() {
  printf 'http://127.0.0.1:8090%s-gone\n' $night > $conf/ping-night
  printf 'http://127.0.0.1:8090%s-gone\n' $practice > $conf/ping-practice
  server-backup > /tmp/work/night 2>&1 || { cat /tmp/work/night; fail "the night failed"; return 1; }
  [ "$(kept north) $(kept south) $(stored north) $(stored south)" = '1 1 1 1' ] || fail "$(ls $copies/* $store/*)" || return 1
  grep -q 'did not get the signal' /tmp/work/night || { cat /tmp/work/night; fail "the log does not say so"; return 1; }
  fails 'the practice was told to no check' server-backup-tell practice || return 1
  [ "$(signals)" = "$night-gone $practice-gone" ] || fail "sent: $(signals)" || return 1
  rm /tmp/work/requests  # these addresses are none of the set-up's
}

a_new_database_joins_by_itself() {
  local third=third-before-release  # an ending that a release's copy has, and this database's own name
  local each="north south $third"
  server-backup || return 1
  as postgres createdb $third; sql $third 'create table t (id int); insert into t values (1)'
  rm -rf $copies $store
  server-backup || return 1
  [ "$(ls $copies | xargs) $(ls $store | xargs)" = "$each $each" ] || fail "$(ls $copies $store)" || return 1
  rm -rf $copies $store; leave_out $third
  server-backup || return 1
  [ "$(ls $copies | xargs) $(ls $store | xargs)" = 'north south north south' ] || fail "$(ls $copies $store)"
}

one_failing_database_does_not_stop_the_rest() {
  as postgres createdb a_first
  dump_becomes '[ "$3" != a_first ] && exec /usr/bin/pg_dump "$@"'
  fails 'a_first is not copied' server-backup || return 1
  grep -qx 'FAILED: a_first' /tmp/work/out || { cat /tmp/work/out; return 1; }
  [ "$(kept a_first) $(kept north) $(kept south) $(stored a_first) $(stored north) $(stored south)" = '0 1 1 0 1 1' ] || fail "$(ls $copies/* $store/*)"
}

a_stuck_copy_is_given_up() {
  local ended=0
  stuck || ended=1
  sql postgres "select pg_terminate_backend(pid) from pg_stat_activity
    where application_name = 'holder' or usename = 'server_backup_check'" >/dev/null; wait
  return $ended
}
ended_whole() {  # nothing of a copy that was given up is still at work, and the next can start
  local left
  left=$(sql postgres "select application_name, query from pg_stat_activity
    where backend_type = 'client backend' and pid <> pg_backend_pid() and application_name <> 'holder'")
  [ -z "$left" ] || fail "still at work in Postgres: $left" || return 1
  left=$(grep -laE '[p]g_dump|[p]g_restore|[s]erver-backup' /proc/[0-9]*/cmdline 2>/dev/null)
  [ -z "$left" ] || fail "still at work: $(cat $left | tr '\0' ' ')" || return 1
  flock -n /run/server-backup.lock true || fail "the lock is still held" || return 1
  nothing_left
}
stuck() {
  # Its own code never ends in the check, lets no one call it off, and holds the check's database.
  as postgres createdb a_stuck
  sql a_stuck "create function public.hang(text) returns boolean language plpgsql as \$\$ begin
      if current_user = 'server_backup_check' then alter database server_backup_check is_template true; end if;
      while current_user = 'server_backup_check' loop
        begin perform pg_sleep(60); exception when query_canceled then null; end;
      end loop; return true; end \$\$;
    create table names (name text check (public.hang(name))); insert into names values ('Test Person')" || return 1
  SERVER_BACKUP_LIMIT=4 fails 'a_stuck never ends' timeout 30 server-backup || return 1
  grep -qx 'FAILED: a_stuck' /tmp/work/out && grep -qx 'a_stuck: given up: not done in 4 seconds' /tmp/work/out || { cat /tmp/work/out; return 1; }
  [ "$(kept a_stuck) $(kept north) $(kept south) $(stored north) $(stored south)" = '0 1 1 1 1' ] || fail "$(ls $copies/* $store/*)" || return 1
  ended_whole || return 1

  # Someone takes a table between its dump and its count, which then waits for it.
  dump_becomes '/usr/bin/pg_dump "$@"; touch /tmp/work/dumped; until [ -e /tmp/work/held ]; do sleep 0.05; done'
  { until_there /tmp/work/dumped
    PGAPPNAME=holder as postgres psql -Xqd north -c 'begin' -c 'lock table people' -c '\! touch /tmp/work/held' -c 'select pg_sleep(60)'; } >/dev/null 2>&1 &
  SERVER_BACKUP_LIMIT=2 fails 'north is held' timeout 30 server-backup before-release north || return 1
  [ -e /tmp/work/held ] && [ "$(cat /tmp/work/out)" = 'north: given up: not done in 2 seconds' ] || { cat /tmp/work/out; return 1; }
  ended_whole || return 1

  # Or it is stopped by hand.
  local copying
  dump_becomes 'touch /tmp/work/started; sleep 60'
  server-backup before-release north & copying=$!
  until_there /tmp/work/started || return 1
  kill $copying; ! wait $copying || fail "it was not stopped" || return 1
  ended_whole || return 1

  rm /tmp/shim/pg_dump
  printf '#!/bin/bash\necho "$*" >> /tmp/work/limits\nexec /usr/bin/timeout "$@"\n' > /tmp/shim/timeout; chmod 755 /tmp/shim/timeout
  server-backup before-release south || return 1
  grep -q ' 600 ' /tmp/work/limits || fail "the limit is not 10 minutes"
}

a_missing_database_is_told_until_left_out() {
  local _
  as postgres createdb third; sql third 'create table t (id int)'
  server-backup || return 1
  drop third
  for _ in 1 2; do  # each night
    rm -rf $copies/north $copies/south $store
    fails 'third is gone' server-backup || return 1
    grep -qx 'FAILED: third' /tmp/work/out || { cat /tmp/work/out; return 1; }
    [ "$(kept third) $(stored north) $(stored south) $(stored third)" = '1 1 1 0' ] || fail "$(ls $copies/* $store/*)" || return 1
  done
  leave_out third
  server-backup
}

# What must be in no log, no signal and no other user's sight.
secrets=('Test Person' server-secret-key token-server upload-token night-code practice-code AGE-SECRET-KEY
  "$(printf %s server:server-secret-key | base64)")
only_signals() {  # <requests>: a signal is an address, and nothing with it
  python3 - "$1" <<'P'
import json, sys
signals = [r for r in map(json.loads, open(sys.argv[1])) if r['path'].startswith('/ping/')]
assert signals, 'no signal was sent'
for r in signals:
    assert r['path'] in ('/ping/night-code', '/ping/night-code/fail', '/ping/practice-code') and r['body'] == '', r
    assert set(r['headers']) <= {'Host', 'User-Agent', 'Accept'} and r['headers']['User-Agent'].startswith('curl/'), r
P
}
no_record_or_key_in_a_log_or_signal() {  # the last: every run of the cases before it
  local secret
  [ "$(grep -c '^FAILED: ' /tmp/said)" -ge 10 ] && grep -q '^north: stored' /tmp/said || fail "the runs before this one were not read" || return 1
  for secret in "${secrets[@]}"; do
    ! grep -aF -- "$secret" /tmp/said || fail "in a log: $secret" || return 1
    ! grep -aF -- "$secret" "$log" || fail "in Postgres's log: $secret" || return 1
  done
  only_signals /tmp/asked
}

no_secret_or_record_leaves_the_job() {
  local secret watching
  touch /tmp/work/slow  # so that each command is there long enough to be seen
  ( until [ -e /tmp/work/stop ]; do cat /proc/[0-9]*/cmdline /proc/[0-9]*/environ 2>/dev/null | tr '\0' ' '; echo; done > /tmp/work/seen ) & watching=$!
  the_service_runs >/tmp/work/night 2>&1; local ran=$?
  dump_becomes '[ "$3" != south ] && exec /usr/bin/pg_dump "$@"'
  the_service_runs >>/tmp/work/night 2>&1
  touch /tmp/work/stop; wait $watching
  [ $ran = 0 ] && grep -q 'FAILED: south' /tmp/work/night || { cat /tmp/work/night; return 1; }
  for secret in 'pg_dump -Fc' server-backup-store 'server-backup-tell night fail' 'curl '; do
    grep -aqF -- "$secret" /tmp/work/seen || fail "never seen: $secret" || return 1
  done
  for secret in "${secrets[@]}"; do
    ! grep -aqF -- "$secret" /tmp/work/seen || fail "in a command or its environment: $secret" || return 1
  done
  ! grep -raqE 'PGDMP|Test Person' $store || fail "a copy left unencrypted" || return 1
  only_signals /tmp/work/requests
}

# Debian's own cluster, which a server's is: its pg_hba.conf lets a system user sign in as the role of its name.
# Its psql is a wrapper that takes most of a night's second here, so the cases use the real one.
ln -s /usr/lib/postgresql/16/bin/psql /usr/local/bin/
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
bash /src/install.sh && bash /src/install.sh || mkdir -p $conf
age-keygen -o /root/owner-key 2>/dev/null
python3 /src/test/stand-in.py &
for _ in $(seq 100); do curl -s http://127.0.0.1:8090/up >/dev/null && break; sleep 0.05; done

check the_timer_is_for_half_past_two_in_india_and_catches_up
check a_copy_holds_every_table
check a_bad_copy_is_not_kept_and_a_good_one_is
check an_empty_database_passes
check copies_go_after_14_days_but_never_the_newest
check a_release_waits_for_the_copy_at_work
check a_databases_own_code_has_no_power_in_the_check
check an_extension_only_a_superuser_may_load_is_named
check an_odd_database_name_fails_and_is_told
check a_stored_copy_opens_only_with_the_owners_key
check a_wrong_checksum_fails
check the_fifth_try_stores_and_a_fifth_failure_fails
check a_good_night_signals_and_a_bad_one_says_so_at_once
check a_watcher_that_does_not_answer_costs_no_copy
check a_watcher_that_does_not_know_the_check_was_not_told
check a_new_database_joins_by_itself
check one_failing_database_does_not_stop_the_rest
check a_stuck_copy_is_given_up
check a_missing_database_is_told_until_left_out
check no_secret_or_record_leaves_the_job
check no_record_or_key_in_a_log_or_signal
exit $failed
