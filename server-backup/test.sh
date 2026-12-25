#!/bin/bash
# Runs the job as it runs on a server, as root beside a Postgres 16, in a throwaway
# container that reaches nothing outside; beside it the set-up, in one of its own, and the
# practice, which starts its own. Needs Docker and age. Prints "ok <case>" or "FAIL <case>",
# and ends 1 if any failed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
image=server-backup-test
docker build -q -t "$image" "$here/test" >/dev/null
cases() { docker run --rm --name "$image-$$-$1" --network none -v "$here:/src:ro" --entrypoint bash "$image" "/src/test/$1.sh"; }
said=$(mktemp -d)
trap 'rm -rf "$said"' EXIT
cases setup > "$said/setup" 2>&1 & setup=$!
bash "$here/test/practice.sh" "$image" > "$said/practice" 2>&1 & practice=$!
ended=0
cases inside || ended=1
wait $setup || ended=1
wait $practice || ended=1
cat "$said/setup" "$said/practice"
exit $ended
