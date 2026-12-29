#!/bin/bash
# The set-up's cases, as root in a container of their own, which is the owner's computer and
# the server in one: "ssh" runs the command here, as a server would.
set -u
failed=0
export PATH=/tmp/shim:$PATH SERVER_BACKUP_STORE_API=http://127.0.0.1:8090
conf=/etc/server-backup
export HOME=/tmp/pc
opening=/tmp/pc/server-backup-key.txt
night=https://hc-ping.com/11111111-2222-4333-8444-555555555555
practice=https://hc-ping.com/66666666-7777-4888-9999-000000000000
mkdir /tmp/work /tmp/shim

fail() { echo "$*"; return 1; }
types() {  # [the master key] [the word that starts it]
  printf '%s\n' 'for ssh|the-server' 'its ID|master' "key itself|${1-master-secret-key}" "for the night|$night" \
    "for the practice|$practice" "Go on|${2-yes}" > /tmp/work/typed
}
not_set_up() { rm -f /etc/server-backup/{settings,store.json,ping-night,ping-practice}; }
sets_up() {
  local ended=0
  python3 /src/test/terminal.py /src/setup.py > /tmp/work/shown || ended=1
  cat /tmp/work/shown >> /tmp/said
  return $ended
}
does() { sets_up || { cat /tmp/work/shown; fail "it was not set up"; }; }
stops() {  # <why> <words it must say>
  ! sets_up || { cat /tmp/work/shown; fail "it went on: $1"; return 1; }
  grep -qF -- "$2" /tmp/work/shown && ! grep -q Traceback /tmp/work/shown || { cat /tmp/work/shown; fail "it does not say: $2"; return 1; }
  [ ! -e $conf/settings ] || fail "it counts as finished: $1"
}
asked() { grep -c "/$1" /tmp/work/requests; }
holds() {  # <what>: python that must hold of what the store has. key, bucket and file are the last of each
  curl -s http://127.0.0.1:8090/state | python3 -c '
import json, sys
has = json.load(sys.stdin)
keys = {name: key for name, key in has["keys"].items() if name not in ("server", "master")}
buckets = [b for name, b in has["buckets"].items() if name != "b1"]
files = [f for f in has["files"] if f["bucketId"] != "b1"]
key, bucket, file = (list(some)[-1] if some else None for some in (keys.values(), buckets, files))
assert eval(sys.argv[1]), (sys.argv[1], keys, buckets, files)' "$1"
}
found_wrong() {  # <what the store gets wrong> <the line that must say so>
  local keys
  keys=$(curl -s http://127.0.0.1:8090/state | python3 -c 'import json, sys; print(len(json.load(sys.stdin)["keys"]))')
  echo "$1" > /tmp/work/wrong; not_set_up
  stops "$1" "NO   $2" || return 1
  [ "$(grep -c '^  NO ' /tmp/work/shown)" = 1 ] || { cat /tmp/work/shown; fail "$1: more than that is told"; return 1; }
  holds "len(has['keys']) == $keys" || fail "$1: the server's key still works"
}

check() {  # one case, on a server where the job is installed and nothing is set up, with an empty store
  local out server
  rm -rf /etc/server-backup /tmp/pc /tmp/work/*; mkdir /tmp/pc; install -d -m 700 $conf; types
  python3 /src/test/stand-in.py & server=$!
  until curl -s http://127.0.0.1:8090/state >/dev/null; do sleep 0.02; done
  if out=$("$1" 2>&1); then echo "ok   $1"
  else echo "FAIL $1"; printf '%s\n' "$out" | tail -25 | sed 's/^/     /'; failed=1; fi
  kill $server; wait $server 2>/dev/null
}

the_store_locks_30_days_and_removes_within_35() {
  does || return 1
  grep -qE '^The bucket is server-backups-[0-9a-f]{8}, in the region stand-in\.$' /tmp/work/shown || { cat /tmp/work/shown; return 1; }
  holds 'bucket["bucketType"] == "allPrivate" and bucket["fileLockEnabled"] and len(buckets) == 1' || return 1
  holds 'bucket["defaultRetention"] == {"mode": "compliance", "period": {"duration": 30, "unit": "days"}}' || return 1
  # The store looks once a day, so a rule can act a day late. It deletes nothing that is locked.
  holds '[r["fileNamePrefix"] for r in bucket["lifecycleRules"]] == [""]' || return 1
  holds '30 < bucket["lifecycleRules"][0]["daysFromUploadingToHiding"]' || return 1
  holds 'sum(v for v in bucket["lifecycleRules"][0].values() if v) + 1 <= 35' || return 1
  holds 'len(files) == 1 and file["mode"] == "compliance" and file["until"] - file["uploadTimestamp"] == 30 * 86400000' || return 1

  holds 'bucket["bucketInfo"] == {}' || fail "a later set-up would take this bucket for an unfinished one" || return 1

  local lock='locked for 30 days, and nobody can lift that'
  found_wrong governance "$lock: it says governance, 30.0 days" || return 1
  found_wrong '29 days' "$lock: it says compliance, 29.0 days" || return 1
  found_wrong '40 days' 'removed by itself: hidden after 31 days, deleted 1 day later' || return 1
  found_wrong public 'the bucket is private'
}

the_servers_key_only_adds() {
  does || return 1
  holds 'len(keys) == 1 and key["may"] == ["writeFiles"] and key["buckets"] == [bucket["bucketId"]]' || return 1
  ! grep -rqF AGE-SECRET-KEY $conf /root || fail "the opening key is on the server" || return 1

  local tried only="the server's key adds files to this bucket, and has no other right"
  for tried in read:reading list:listing delete:deleting; do
    found_wrong "holds ${tried%:*}Files" "the server's key is refused ${tried#*:}" || return 1
  done
  found_wrong 'says readFiles' "$only" || return 1
  found_wrong 'any bucket' "$only"
}

the_setup_never_runs_over_a_finished_one() {
  local before key
  state() { cat $conf/* "$opening" | md5sum; stat -c '%Y %n' $conf/* "$opening"; wc -l < /tmp/work/requests; }
  does || return 1
  before=$(state)
  ! sets_up || fail "it ran over a finished one" || return 1
  grep -q 'set up already' /tmp/work/shown && [ "$(state)" = "$before" ] || { cat /tmp/work/shown; fail "something changed"; return 1; }

  # One that stops half way is no finished one, and the next uses the opening key it made, and its bucket.
  not_set_up; rm -f "$opening" /tmp/work/requests
  echo ping-night > /tmp/work/cut; stops 'the line broke' 'ping-night could not be written' || return 1
  key=$(md5sum "$opening") || return 1
  echo store.json > /tmp/work/cut; stops 'the line broke' 'store.json could not be written' || return 1
  [ "$(asked b2_create_bucket)" = 1 ] || fail "a second bucket for one server" || return 1
  [ "$(asked b2_create_key) $(asked b2_delete_key)" = '2 2' ] || fail "a key of a run that stopped still works" || return 1
  echo settings > /tmp/work/cut; stops 'the line broke at the last file' 'settings could not be written' || return 1
  rm /tmp/work/cut; does || return 1
  [ "$(md5sum "$opening")" = "$key" ] || fail "the opening key was lost" || return 1
  grep -qx "RECIPIENT=\"$(age-keygen -y "$opening")\"" $conf/settings || fail "$(cat $conf/settings)" || return 1

  # What stops it before it made anything.
  not_set_up; rm -f "$opening" /tmp/work/requests; touch /tmp/work/requests
  types master-wrong-key; stops 'a wrong master key' 'did not take that key (401 unauthorized)' || return 1
  types master-secret-key no; stops 'no yes was typed' 'Nothing was changed' || return 1
  types master-secret-key $'\003'; stops 'Ctrl-C' 'Stopped by you' || return 1
  types master-secret-key $'\004'; stops 'Ctrl-D' 'Stopped by you' || return 1
  types; sed -i 's|^for the practice.*|for the practice\|https://healthchecks.io/checks/1/|' /tmp/work/typed
  stops 'the page of a check, not its address' 'https://hc-ping.com/' || return 1
  types; sed -i "s|^for the practice.*|for the practice\|$night|" /tmp/work/typed; stops 'one address for both' 'are the same one' || return 1
  types; sed -i 's/^for ssh.*/for ssh|-oProxyCommand=true/' /tmp/work/typed; stops 'an option for a name' 'not a name for ssh' || return 1
  types; sed -i 's/^for ssh.*/for ssh|elsewhere/' /tmp/work/typed; stops 'no such server' 'could not be reached' || return 1
  types; touch /tmp/work/not-root; stops 'a user with no power' 'is not root' || return 1
  rm /tmp/work/not-root; rmdir $conf; stops 'no job there' 'not installed' || return 1
  install -d -m 700 $conf
  types; cut -d '|' -f 2 /tmp/work/typed | /src/setup.py > /tmp/work/shown 2>&1
  grep -q 'in a terminal of your own' /tmp/work/shown || { cat /tmp/work/shown; fail "it ran with no terminal"; return 1; }
  [ ! -e "$opening" ] && [ "$(asked b2_create)" = 0 ] || fail "something was made" || return 1
  echo 'not a key' > "$opening"; stops 'a file with no key in it' 'holds no opening key' || return 1
  [ "$(cat "$opening")" = 'not a key' ] && [ "$(asked b2_create)" = 0 ] || fail "it was written over" || return 1
  rm "$opening"; echo garbage > /tmp/work/wrong; stops 'a page that is not of the store' 'did not do what was asked'
}

the_setup_shows_and_keeps_no_secret() {  # the last: every run of the cases before it
  local secret
  echo echo > /tmp/work/wrong; stops 'an answer that repeats a key' '(400, to b2_create_key)' || return 1
  rm /tmp/work/wrong; does || return 1
  [ "$(stat -c '%a %n' $conf/* | xargs) $(stat -c %a "$opening")" = \
    "600 $conf/ping-night 600 $conf/ping-practice 600 $conf/settings 600 $conf/store.json 600" ] || fail "$(ls -la $conf /tmp/pc)" || return 1
  [ "$(find $conf /tmp/pc -type f | wc -l)" = 5 ] || fail "more was left: $(find $conf /tmp/pc -type f)" || return 1
  # The job reads them as they are.
  printf '#!/bin/bash\ncat >> /tmp/work/signals\necho OK\n' > /tmp/shim/curl; chmod 755 /tmp/shim/curl
  server-backup-tell night && server-backup-tell practice; rm /tmp/shim/curl
  [ "$(cat /tmp/work/signals)" = "$(printf 'url = "%s"\n' $night $practice)" ] || fail "$(cat /tmp/work/signals)" || return 1
  (. $conf/settings && [ "${LEAVE_OUT?}" = '' ] && [ "$RECIPIENT" = "$(age-keygen -y "$opening")" ]) || fail "$(cat $conf/settings)" || return 1

  [ "$(grep -c '^Done' /tmp/said)" -ge 5 ] && grep -aq setup.py /tmp/seen || fail "the runs before this one were not read" || return 1
  for secret in secret-key wrong-key AGE-SECRET-KEY-1 token- ${night##*/} ${practice##*/} "$(printf %s master:master-secret-key | base64)"; do
    ! grep -aF -- "$secret" /tmp/said || fail "shown: $secret" || return 1
    ! grep -aF -- "$secret" /tmp/seen || fail "in a command or its environment: $secret" || return 1
  done
  rm /tmp/work/typed
  ! grep -rlF master-secret-key $conf /tmp /root /var/tmp || fail "the master key was kept"
}

install -m 755 /src/server-backup-store /src/server-backup-tell /usr/local/sbin/
cat > /tmp/shim/ssh <<'S'
#!/usr/bin/python3
import glob, os, socket, subprocess, sys
with open('/tmp/seen', 'ab') as seen:
    for path in glob.glob('/proc/[0-9]*/cmdline') + glob.glob('/proc/[0-9]*/environ'):
        try:
            seen.write(open(path, 'rb').read().replace(b'\0', b' ') + b'\n')
        except OSError:
            pass
server, command = sys.argv[1:]
if server != 'the-server':
    sys.exit(255)
given = sys.stdin.buffer.read()
# A line that breaks: of what a command with the word in "cut" is to write, 9 bytes arrive.
if os.path.exists('/tmp/work/cut') and 'umask' in command and open('/tmp/work/cut').read().strip() in command:
    given = given[:9]
# A server's sshd gives a command a socket to read from, and not a pipe.
ours, theirs = socket.socketpair()
ours.sendall(given)
ours.shutdown(socket.SHUT_WR)
sys.exit(subprocess.run(['bash', '-c', command], stdin=theirs, user='nobody' if os.path.exists('/tmp/work/not-root') else None,
                        env={'HOME': '/root', 'PATH': '/usr/bin:/bin', 'SERVER_BACKUP_PAUSE': '0'}).returncode)
S
printf '#!/bin/bash\necho "$*" >> /tmp/seen\nexec /usr/bin/age-keygen "$@"\n' > /tmp/shim/age-keygen
chmod 755 /tmp/shim/*

check the_store_locks_30_days_and_removes_within_35
check the_servers_key_only_adds
check the_setup_never_runs_over_a_finished_one
check the_setup_shows_and_keeps_no_secret
exit $failed
