#!/bin/bash
# Runs the job as it runs on a server, as root beside a Postgres 16, in a throwaway
# container that reaches nothing outside. Needs Docker. Prints "ok <case>" or "FAIL <case>",
# and ends 1 if any failed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
image=server-backup-test
docker build -q -t "$image" "$here/test" >/dev/null
docker run --rm --name "$image-$$" --network none -v "$here:/src:ro" --entrypoint bash "$image" /src/test/inside.sh
