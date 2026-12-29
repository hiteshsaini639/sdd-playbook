#!/bin/bash
# practice.sh <image>: the practice's cases. They run on this computer itself, as the practice
# does, which starts a container of its own each time. "ssh" is a stand-in for the server.
set -u
image=$1
here=$(cd "$(dirname "$0")/.." && pwd)
failed=0
work=$(mktemp -d)
end() {  # a case that failed can leave a practice at work
  local pid
  for pid in $(cat "$work"/*/pid 2>/dev/null); do
    kill -KILL -- "-$pid" 2>/dev/null
    docker rm -f "server-backup-practice-$pid" >/dev/null 2>&1
  done
  docker rm -f "$image-$$-making" >/dev/null 2>&1
  rm -rf "$work"
}
trap end EXIT
export DOCKER_CONFIG=${DOCKER_CONFIG:-$HOME/.docker}

fail() { echo "$*"; return 1; }
check() {
  local out
  if out=$("$1" 2>&1); then echo "ok   $1"
  else echo "FAIL $1"; printf '%s\n' "$out" | tail -25 | sed 's/^/     /'; failed=1; fi
}

# A copy as the night makes it, what the night said of it, and one whose own code tries to
# take power and then never ends.
docker run --rm -i --name "$image-$$-making" --network none -v "$here:/src:ro" --entrypoint bash "$image" -s <<'MAKE' 2> "$work/making" | tar -x -C "$work"
set -e
exec 3>&1 >&2
as() { runuser -u "$1" -- "${@:2}"; }
ln -s /usr/lib/postgresql/16/bin/psql /usr/local/bin/
printf '#!/bin/sh\n' > /usr/local/bin/systemctl; chmod 755 /usr/local/bin/systemctl
pg_createcluster 16 main -o fsync=off --start
bash /src/install.sh
mkdir /root/out; cd /root/out
age-keygen -o key; age-keygen -o another-key
sealed() { age -r "$(age-keygen -y key)" > "$1"; }
as postgres createdb north
as postgres psql -Xq -d north -c "create table people (id int primary key, name text); insert into people select n, 'Test Person' from generate_series(1, 40) n;
  create table \"Visits, all\" (at date) partition by range (at); create table visits_2026 partition of \"Visits, all\" for values from ('2026-01-01') to ('2027-01-01');
  insert into \"Visits, all\" values ('2026-05-01'), ('2026-06-01')"
server-backup one north > night
file=$(ls /root/server-backups/north)
sealed "$file.age" < "/root/server-backups/north/$file"
# Through a pipe, so that its rows are what comes last.
as postgres pg_dump -Fc -d north | head -c -40 | sealed broken-20260101T000000Z.dump.age
useradd --system project; as postgres createuser project; as postgres createdb -O project hostile
as project psql -Xq -d hostile < /src/test/hostile.sql
as project psql -Xq -d hostile -c "create or replace function public.fine(int) returns boolean language plpgsql immutable as
  \$\$ begin perform public.take(); perform pg_sleep(600); return true; end \$\$"
as postgres pg_dump -Fc -d hostile | sealed hostile-20260101T000000Z.dump.age
tar -c . >&3
MAKE
north=$(cd "$work" && ls north-*.age)
hostile=hostile-20260101T000000Z.dump.age

mkdir "$work/bin"
cat > "$work/bin/ssh" <<'S'
#!/bin/bash
echo "$*" >> "$RUN/asked"
[ ! -e "$RUN/unreachable" ] || exit 255
if [[ $2 == journalctl* ]]; then bash -c "$2"; fi
S
printf '#!/bin/bash\ncat "$RUN/../night"\n' > "$work/bin/journalctl"
chmod 755 "$work/bin/"*

# Each run has a folder of its own for all that it could write.
practice() {  # <run> <answer> <copy> <key> [<server>]
  export RUN=$work/$1; mkdir -p "$RUN/home"
  echo "$2" | HOME=$RUN/home TMPDIR=$RUN/home PATH=$work/bin:$PATH "$here/practice.sh" "$work/$3" "$work/$4" "${5-the-server}" > "$RUN/said" 2>&1
}
asked() { grep -xF 'the-server server-backup-tell practice' "$work/$1/asked" 2>/dev/null | wc -l; }
containers() { docker ps -aq --filter "name=^server-backup-practice-$1"; }
nothing_left() {  # <run>
  [ -z "$(find "$work/$1/home" -type f)" ] || fail "$1 left a file: $(find "$work/$1/home" -type f)"
}
refused() {  # <run> <words it must say>
  grep -qF -- "$2" "$work/$1/said" || { cat "$work/$1/said"; fail "$1: it does not say: $2"; return 1; }
  [ "$(asked "$1")" = "${3-0}" ] || fail "$1: the watcher was told" || return 1
  nothing_left "$1"
}

the_practice_opens_a_copy_and_says_what_the_night_said() {
  local run runs=() line before
  before=$(cd "$work" && md5sum "$north" key)
  head -c -40 "$work/$north" > "$work/cut-20260101T000000Z.dump.age"
  cp "$work/$north" "$work/renamed.age"
  mkdir "$work/deaf"; touch "$work/deaf/unreachable"
  practice yes yes "$north" key & runs+=($!)
  refuses() { ( ! practice "$@" ) & runs+=($!); }
  refuses no no "$north" key
  refuses silent '' "$north" key
  refuses wrong yes "$north" another-key
  refuses cut yes cut-20260101T000000Z.dump.age key
  refuses broken yes broken-20260101T000000Z.dump.age key
  refuses renamed yes renamed.age key
  refuses option yes "$north" key -oProxyCommand=true
  refuses deaf yes "$north" key
  for run in "${runs[@]}"; do wait "$run" || { tail -n 5 "$work"/{yes,no,silent,wrong,cut,broken,renamed,option,deaf}/said; fail "a run did not end as it should"; return 1; }; done

  line=$(grep ': proved: ' "$work/night")
  [ "$line" = 'north: proved: 3 tables, 42 rows' ] && grep -qxF "$line" "$work/yes/said" || { cat "$work/night" "$work/yes/said"; fail "not the night's line"; return 1; }
  [ "$(asked yes)" = 1 ] || { cat "$work/yes/said"; fail "the watcher was not told once"; return 1; }
  nothing_left yes || return 1
  # The command it gives for the night's line finds that line.
  RUN=$work/yes PATH=$work/bin:$PATH bash -c "$(sed -n 's/^  ssh /ssh /p' "$work/yes/said" | head -n 1)" | grep -qxF "$line" || { cat "$work/yes/said"; fail "its command does not find the night's line"; return 1; }

  refused no 'was not told' && refused silent 'was not told' || return 1
  refused wrong 'does not open' && refused cut 'does not open' || return 1
  refused broken 'The practice failed' || return 1
  refused renamed 'its name' && refused option 'not a name for ssh' || return 1
  refused deaf 'ssh the-server server-backup-tell practice' 1 || return 1
  [ "$(cd "$work" && md5sum "$north" key)" = "$before" ] || fail "the copy or the key was changed"
}

# Starts one that never ends, as a terminal would: a group of its own, which Ctrl-C reaches whole.
stuck() {  # <run> <seconds it may take>
  export RUN=$work/$1; mkdir -p "$RUN/home"
  HOME=$RUN/home TMPDIR=$RUN/home PATH=$work/bin:$PATH SERVER_BACKUP_LIMIT=$2 \
    setsid env --default-signal=INT "$here/practice.sh" "$work/$hostile" "$work/key" the-server > "$RUN/said" 2>&1 <<< yes &
  pid=$!
  echo $pid > "$RUN/pid"
  at=server-backup-practice-$pid
}
sleeps() {  # until the copy's own code is at work
  local _
  for _ in $(seq 200); do
    kill -0 "$pid" 2>/dev/null || break
    [ "$(docker exec "$at" runuser -u postgres -- psql -XAtc "select 1 from pg_stat_activity where wait_event = 'PgSleep'" postgres 2>/dev/null)" != 1 ] || return 0
    sleep 0.1
  done
  cat "$RUN/said"; fail "the copy's code never ran"
}
gone() {  # <run> <seconds>
  local _
  for _ in $(seq $(($2 * 10))); do [ -n "$(containers "$pid")" ] || { nothing_left "$1"; return; }; sleep 0.1; done
  fail "$1: its container is still there"
}

a_copy_in_practice_has_no_power_and_no_way_out() {
  local pid at
  stuck shut 600; sleeps || return 1
  [ "$(docker inspect -f '{{.HostConfig.NetworkMode}} {{json .Mounts}} {{json .HostConfig.Binds}} {{.HostConfig.LogConfig.Type}} {{.HostConfig.Privileged}}' "$at")" = 'none [] null none false' ] ||
    { docker inspect -f '{{json .HostConfig}} {{json .Mounts}}' "$at"; fail "it has a network, a folder or a log on the disk"; return 1; }
  [ "$(docker inspect -f '{{.HostConfig.Memory}}' "$at")" = "$(docker inspect -f '{{.HostConfig.MemorySwap}}' "$at")" ] || fail "its memory can go to the disk" || return 1
  [ "$(docker exec "$at" sh -c 'stat -f -c %T "$(runuser -u postgres -- psql -XAtc "show data_directory" postgres)"')" = tmpfs ] || fail "its records are on the disk" || return 1
  docker diff "$at" | grep -v ' /\(etc\|run\|var\|usr\|tmp\|root\)\(/\|$\)' && { fail "more was written than it needs"; return 1; }
  [ "$(docker exec "$at" runuser -u postgres -- psql -XAtc "select string_agg(rolname, ' ') from pg_roles where rolsuper" postgres)" = postgres ] || fail "its code made a superuser" || return 1
  kill -TERM "$pid"; gone shut 5
}

a_practice_that_is_cut_off_leaves_nothing() {
  local pid at
  stuck ctrl-c 600; sleeps || return 1
  kill -INT -- "-$pid"; gone ctrl-c 5 || return 1
  [ "$(asked ctrl-c)" = 0 ] || fail "the watcher was told" || return 1
  stuck killed 8; sleeps || return 1
  kill -KILL "$pid"; gone killed 12 || return 1
  stuck late 3; wait "$pid" && fail "it passed" && return 1
  refused late 'not done in 3 seconds' && gone late 1
}

cases=(the_practice_opens_a_copy_and_says_what_the_night_said a_copy_in_practice_has_no_power_and_no_way_out a_practice_that_is_cut_off_leaves_nothing)
[ -s "$work/night" ] || { echo "FAIL no copy to practise with"; sed 's/^/     /' "$work/making"; exit 1; }
for name in "${cases[@]}"; do check "$name" > "$work/$name.out" & done
wait
for name in "${cases[@]}"; do cat "$work/$name.out"; done
! grep -q ^FAIL "$work"/*.out
