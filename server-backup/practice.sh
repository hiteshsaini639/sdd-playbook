#!/bin/bash
# The practice restore: opens a copy from the store on your own computer, restores it into a
# throwaway Postgres, and says what is in it, to set beside what the night's log said.
#
#   server-backup/practice.sh <copy> <key file> <the server's name for ssh>
#
# The copy is opened in memory and never lies open on the disk. A copy holds its project's
# own code, and restoring runs it: so that Postgres has no network, and no folder of this
# computer. All of it is gone before you are asked anything. Needs Docker and age.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(readlink -f "$0")")
image=postgres:${SERVER_BACKUP_POSTGRES:-16}  # the server's version, or a later one
limit=${SERVER_BACKUP_LIMIT:-1800}  # seconds, after which the container ends by itself
stop() { echo "$*" >&2; exit 1; }

[ $# = 3 ] || { echo "usage: practice.sh <copy> <key file> <the server's name for ssh>" >&2; exit 2; }
copy=$1 key=$2 server=$3
for tool in docker age ssh; do command -v $tool >/dev/null || stop "$tool is not on this computer"; done
[[ ${copy##*/} =~ (([A-Za-z0-9_-]+)-[0-9]{8}T[0-9]{6}Z)\.dump ]] || stop "$copy: its name does not say which copy it is: <database>-<time>.dump.age"
file=${BASH_REMATCH[1]}.dump database=${BASH_REMATCH[2]}
[[ $server =~ ^[A-Za-z0-9_][A-Za-z0-9_.@-]*$ ]] || stop "$server: not a name for ssh"
[ -f "$copy" ] && [ -f "$key" ] || stop "the copy and the key must each be a file"
# The whole of it, since age finds a copy that was cut off only at its end.
age -d -i "$key" "$copy" > /dev/null || stop "$copy does not open with that key"
docker image inspect "$image" >/dev/null 2>&1 || docker pull -q "$image" >/dev/null

# What runs in the container: a Postgres with the role and the system user that install.sh
# makes, and then the job's own check of a copy. $1 is the job, $2 the database's name.
inside='
set -euo pipefail
cd /
data=/var/lib/postgresql/data/practice
useradd --system --no-create-home server_backup_check
mkdir -m 700 "$data"; chown postgres "$data"
runuser -u postgres -- initdb -D "$data" --auth peer --no-sync > /dev/null
runuser -u postgres -- pg_ctl -D "$data" -l "$data/log" -o "-c listen_addresses= -c fsync=off" start > /dev/null
runuser -u postgres -- psql -Xq -d postgres -c "create role server_backup_check login"
printf "%s\n" "$1" > /usr/local/sbin/server-backup
chmod 755 /usr/local/sbin/server-backup
server-backup try "$2"
'
# Half of this computer's memory. The same figure for memory and swap together means no swap,
# which is on the disk. The records get less, so that a large copy is refused, not killed.
memory=$(awk '/^MemTotal/ { print int($2 / 2) }' /proc/meminfo)
records=$((memory * 3 / 4))
name=server-backup-practice-$$
run=
end() {
  [ -z "$run" ] || kill -KILL "$run" 2>/dev/null || true
  docker rm -f "$name" >/dev/null 2>&1 || true
}
trap end EXIT

echo "$file opens with that key. Restoring it, which can take some minutes."
# In the background, so that Ctrl-C ends this at once. Docker's own log would be on the disk.
age -d -i "$key" "$copy" |
  docker run --rm -i --name "$name" --network none --log-driver none \
    --cap-drop ALL --cap-add CHOWN --cap-add SETUID --cap-add SETGID --security-opt no-new-privileges \
    --memory "${memory}k" --memory-swap "${memory}k" --tmpfs "/var/lib/postgresql/data:size=${records}k" \
    --entrypoint timeout "$image" -s KILL "$limit" bash -c "$inside" practice "$(< "$here/server-backup")" "$database" &
run=$!
ended=0
wait $run || ended=$?
run=
[ $ended != 137 ] || stop "Given up: not done in $limit seconds, or out of memory."
[ $ended = 0 ] || stop "The practice failed. If the server has a later Postgres than this ${image#*:}, put SERVER_BACKUP_POSTGRES=<its version>
before the command. It is done in memory: more than $((records / 1000000)) GB of records does not fit on this computer."

cat <<WORDS

The night's own line for the same copy:
  ssh $server "journalctl -u server-backup --no-pager | grep -B 1 'kept: $file'"

WORDS
printf 'Are the tables and the rows the same in both? Type yes: '
read -r answer || true
echo
[ "${answer,,}" = yes ] || stop "Then this practice does not count, and the watcher was not told."
ssh "$server" server-backup-tell practice < /dev/null || stop "The copy is good, but the watcher was not told. Do that once the server answers:
  ssh $server server-backup-tell practice"
echo "The watcher was told. Write it down where the project keeps its practices: $(date +%F), $file.
Then delete $copy, and the key's file if the key is in your password manager and on paper."
