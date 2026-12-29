#!/bin/bash
# Run on the server as root, from a copy of this folder: puts the job in place, or its newer
# version. It starts no timer.
set -euo pipefail
cd "$(dirname "$0")"
check=server_backup_check
for tool in age curl python3; do
  command -v $tool >/dev/null || { echo "$tool is not installed: apt-get install $tool"; exit 1; }
done
sql() { (cd / && runuser -u postgres -- psql -XqAt -v ON_ERROR_STOP=1 -d postgres -c "$1"); }

# Before 16 a role could hand itself to another, which the code run in a check could do.
[ "$(sql 'show server_version_num')" -ge 160000 ] || { echo "Postgres 16 or later is needed"; exit 1; }
id "$check" >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin "$check"
[ "$(sql "select 1 from pg_roles where rolname = '$check'")" = 1 ] || sql "create role $check"
# The role a copy is checked by (server-backup says why). It signs in as the system user of
# its name alone: that code can give it a password, so none it has is ever valid.
sql "alter role $check login nosuperuser nocreatedb nocreaterole noreplication nobypassrls valid until '-infinity'"

install -d -m 700 /etc/server-backup
install -m 755 server-backup server-backup-store server-backup-tell /usr/local/sbin/
install -m 644 server-backup.service server-backup.timer server-backup-failed.service /etc/systemd/system/
systemctl daemon-reload
echo "installed"
