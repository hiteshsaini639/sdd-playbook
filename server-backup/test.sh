#!/bin/bash
# Runs the job as it runs on a server, as root beside a Postgres 16, in a throwaway
# container that reaches nothing outside; and beside it the set-up, in one of its own. Needs
# Docker. Prints "ok <case>" or "FAIL <case>", and ends 1 if any failed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
image=server-backup-test
docker build -q -t "$image" "$here/test" >/dev/null
cases() { docker run --rm --name "$image-$$-$1" --network none -v "$here:/src:ro" --entrypoint bash "$image" "/src/test/$1.sh"; }
said=$(mktemp)
trap 'rm -f "$said"' EXIT
cases setup > "$said" 2>&1 & setup=$!
ended=0
cases inside || ended=1
wait $setup || ended=1
cat "$said"
exit $ended
