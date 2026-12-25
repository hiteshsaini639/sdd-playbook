# ADR-0003 — One backup job for a server: every database, one store, one opening key, one watcher

Status: Accepted · 2026-12-25 · Applies to: every project using this playbook whose database shares a server with others

## Context
A small owner runs several projects on one server and in one Postgres. When each
project writes its own backup, each has scripts, a store, keys and an alert to
keep, and a new project has none until someone remembers. Copies nobody has
restored, and jobs nobody hears from, are found out on the day they are needed.

## Decision
1. One job copies every database on the server each night. It lives in
   `server-backup/`, with its tests, and is installed by copying that folder: a job
   that runs as `root` changes only when someone installs it.
2. The list of databases is read from Postgres each night. A new project needs no
   set-up.
3. One store outside the server, one key that opens the copies, held by the owner
   and never on the server, and one watcher outside, which emails when a night
   fails or is silent.
4. A project that must stand alone is left out by name, and has a job of its own.
5. A copy counts only once it was restored and compared, and a restore away from
   the server is practised every six months.

The steps: `practices/server-backups.md`.

## Why
A project that joins by existing cannot be forgotten. One job is worth testing
properly, against a store that refuses and a database that attacks it, where one
for each project would not be. The owner keeps one key, reads one kind of email
and practises one restore.

## What this rules out
- A backup script in a project's own repo, unless the project is left out by name.
- A key that opens a copy, or may delete one, on the server.
- A project's name, a server or an address in the job or its tests.
- Running the job on a server from a checkout that updates itself.

## Cost accepted
One key opens every project's copies, and losing it loses them all. One fault can
stop every project's copies, which the watcher tells. All share one time, one
number of days and one country, which each privacy page has to name.

## Revisit when
A client's contract asks for its own store, key or country, a database outgrows the
job's limits, or a project moves to a server of its own.
