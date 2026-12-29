# A lost server, rebuilt and timed before it is lost

A restore drill proves that a copy opens. It does not prove that anyone can
build the server the copy goes on. Until the whole rebuild has been done
once, from an empty machine, by the written steps, there are no written
steps: only notes.

## What the backup must hold
Everything the rebuild needs that is in no repo and in nobody's head: the
data, the settings, and the server's own files (the web server's sites, the
certificates, the firewall's rules, the log's and the database engine's
settings). To find what is missing, list what the rebuild copies from the old
server; each must come from the backup.

## The restore is two commands
Fetch, then open. The first needs the network and a read-only key of the
store, and leaves locked files. The second needs the backup's private key and
no network. One command that does both cannot be cut off in between, and a
rehearsal has to be. A real rebuild uses the same two, so the rehearsal tries
the real ones.

## The rehearsal cannot reach a real person
A backend started on production's data sends the mails and notices that are
due. So, in this order:
1. Build an empty virtual machine, under a name nobody can take for the real
   server, and in a terminal whose login to any other server is refused.
2. Fetch the locked night.
3. Close the machine's way out: no network at all, not a firewall rule.
4. Try the way out from inside: the mail server, the push service, the store,
   the real server, a name lookup, by IPv4 and by IPv6. Try some of them
   before closing too: a try that never worked proves nothing by failing.
5. Only now type a key that opens anything. The open command itself refuses
   while the way out is open.

The backup's timers stay off on it: they would write to the real store. The
machine and its disk are deleted the same day, and looked for afterwards.

## Twice: once to correct the guide, once to time it
- **The first run corrects.** Read against the old server, a guide looks
  complete. Done, it is not.
- **The second runs the guide's own text.** Cut the command blocks out of the
  document and run those, not commands typed from memory, on a new empty
  machine. If it needs a step the guide lacks, correct and run again.
- **Each step says what "right" looks like,** so the person doing it at the
  worst moment can tell a fault from a surprise.
- **Restart the machine before calling it done.** What was started by hand
  has not been shown to start by itself.
- **Note each step's start and end,** and say what the total leaves out:
  renting the server, the domain's change and its records' lifetime, finding
  the keys. That time and the age of the last copy are the two figures anyone
  will ask for.

Once a year after that, and the daily check says when one is due.

## Where this came from
In December 2026 a hosting plan ran out unnoticed and the one server was off
for seven hours (`production-deploys.md`). The nightly copies were sound, and
had been restored in drills; the web server's own files were
in none of them, and the guide's step for them was one line. The first
rehearsal found five faults in a guide that had been reviewed: a clone that
fails for whoever has a second account, a pull that asks for a login, a check
that used a method the address refuses, a search that printed nothing of a
list over several lines, and no restart. The second, by the guide's own text,
took 14 minutes from an empty machine to the working site with its checks.
