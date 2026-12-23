# Machines: the laptop you carry, and a spare one

One laptop does the work and goes everywhere. A spare machine, if there is
one, helps only when someone has just made sure it is ready. What each
machine may run for a project's checks and feature loops: → Each
machine's limits, below; how a loop uses a row: `feature-loop.md` →
Machine limits.

## Each machine's limits
Each machine's row lives on it, in no repo, with its network and ssh
hosts: `~/.config/sdd-playbook/machines.md`; read it first. A machine
without one takes the last row below; the first is an example.
**How to tell it**: its `hostname`, or its core count
(`nproc`) where the name is not known. **Checks**: low priority
(`nice -n 19`) and one at a time, or full priority with the slow checks
side by side once the cheap ones pass. **Loops at once**: how many
feature loops may run on it together, each in its own worktree, and the
lock any shared thing is taken behind.

| Machine | How to tell it | Checks | Loops at once |
|---|---|---|---|
| Example: 20+ cores, 32 GB | its `hostname` | Full priority, no `nice`; the slow checks side by side once the cheap ones pass; a build with no heap cap. **Memory is its limit, not load:** every heavy run through `machine/capped`, its memory ceiling, and a test runner capped to what free memory holds (below) | No limit for load; only what their checkouts would share (`feature-loop.md` → Machine limits) |
| Any other | not listed | The strictest: `nice -n 19`, one heavy command at a time, `free -m` before a full check or a build, a build's heap capped | One |

### Memory and network on a laptop
- **Before a test run, or a commit whose hook runs tests: cap the workers
  to what free memory holds.** A Jest worker takes about 1 GB, and a
  working day's apps can hold 12 to 20 GB, so 4 workers, not one per core. A hook
  that sets no cap of its own runs with a preload that makes Node report 5
  CPUs (so Jest starts 4), never with `--no-verify`:
  `NODE_OPTIONS="--require cap-cpus.js" git commit …`, where `cap-cpus.js`
  is `const os=require('os'),c=os.cpus;os.cpus=()=>c().slice(0,5);`. [1]
- **Every heavy run goes under a memory ceiling:** `playbook/machine/capped
  <command>` (`--cpus 5` for a commit whose hook runs tests): a systemd
  user scope with `MemoryMax` (what is free less
  3 GB, at most 12 GB) and no swap, and waits while less than 4 GB would
  be left. Past the ceiling the kernel stops that command alone. Without
  one, it kills Chrome's tabs first, swap fills, and the machine stops
  answering. The hook `guard-heavy.py` refuses a heavy run without it on a machine
  that turned the ceiling on (`machine/install.sh` writes
  `~/.config/sdd-playbook/memory-ceiling`), and only there
  (`machine-checks.md` → The hooks).
- **Never add a flag the script already passes.** `npm test --
  --maxWorkers=4`, when `test` is `jest --maxWorkers='20%'`, hands Jest
  the flag twice, and Jest reads the pair as 20 workers.
  `npx jest --showConfig | grep maxWorkers` shows what it took. Call
  the tool itself, or run the script as it is. [2]
- **Tests run at once share one database server.** Files at once × each
  one's pool stays under its `max_connections` (stock Postgres: 100), or
  unrelated tests time out. Read its log before blaming load. [6]
- **On a network with no IPv4 route** (some ISPs give IPv6 only), hosts
  with IPv4 only (github.com among them) time out. Reach one through the
  ISP's NAT64:
  `curl --resolve <host>:443:[64:ff9b::<its IPv4 in hex>] https://<host>/…`.
  For a tool that cannot (Node's `fetch`), fill its cache by hand and check
  each sha256. [3]
- **Bitbucket's SSH host is `ssh.bitbucket.org`** (Bitbucket moved it off
  `bitbucket.org`, which refuses SSH now). An alias in `~/.ssh/config`
  points there, and a session can fetch and push with
  `GIT_SSH_COMMAND="ssh -o BatchMode=yes"`. Read git's whole error before
  naming a cause. [4]

## The laptop keeps working shut, on charger
A long run (a feature loop, a full test suite, a big copy) must not stop
because the lid was closed or nobody touched the keyboard.
- **On charger, closing the lid only turns the screen off.** Sessions,
  containers, downloads and Wi-Fi carry on (`machine/lid-on-charger.conf`).
- **While a Claude session runs, the machine does not suspend for being
  idle**, on battery too. `machine/claude-keep-awake`, a user service
  started at login, blocks suspend while any `claude` process runs and lets
  go when none does. `systemd-inhibit --list` shows it as "A Claude session
  is working".
- **Shut on battery still suspends.** A laptop in a bag must not keep
  running hot, so unplugging a shut laptop ends the run.
- A screen that turns off or locks stops nothing; only a suspend does.
- Working shut: on a hard surface, never a bed or a sofa, which block the
  vents.
- **A laptop that mostly stays on charger has its battery capped.** Kept
  full and warm all day, a battery loses its capacity much faster. Set it
  from Linux where the laptop offers it
  (`/sys/class/power_supply/BAT0/charge_types`: `Long_Life` on a Lenovo,
  `Custom` with `charge_control_end_threshold` at 80 on a Dell), otherwise in
  the BIOS. Before a day away from a socket, switch to `Standard` the night
  before, and back after.
- **An OLED screen hides what never moves.** A picture that stays for
  months burns in, so the dock hides until the pointer reaches its edge:
  `gsettings set org.gnome.shell.extensions.dash-to-dock dock-fixed false`,
  then the same for `autohide true` and `intellihide false`.
- Set up once per machine, with the next section's pop-ups and workspaces:
  `playbook/machine/install.sh`, from a terminal in the desktop session. It
  asks for sudo once, for the lid rule, and is safe to run again.

## A root step from a session
`sudo` can't ask for a password inside a Claude session: neither the
session's own shell nor the owner's `! <command>` has a terminal for it.
On the laptop's desktop, run it as `pkexec sh -c '…'`: GNOME opens its
password box on the screen, the owner types the password there, and the
session carries on. Say before the call that the box will appear. Only
when there's no desktop (an SSH login), the owner runs the `sudo` line
in a terminal of his own. [5]

A phone over USB for `adb` needs its maker's rule once per laptop,
`/etc/udev/rules.d/51-android.rules`, one line a maker:
`SUBSYSTEM=="usb", ATTR{idVendor}=="2717", MODE="0660", GROUP="plugdev"`
(`2717` is Xiaomi; `lsusb` shows the maker's id). Without it, `adb
devices` says "no permissions". A phone whose `lsusb` line says MTP and
not ADB has USB debugging off, whatever its screen shows.

## Many sessions on one laptop
Several projects, ideas and Claude sessions run at once on one screen. Going
round the terminals to see which one is done wastes the time they save.
- **A session that needs you says so.** A pop-up names the project and the
  account (`myproj-sdd · claude-work`) when a turn of 30 seconds or more
  finishes, with the first line of the reply, and when a session waits for
  an approval; that one stays on screen until clicked. Missed ones wait in
  the list under Super+V. Short turns, headless runs (`claude -p`, a
  feature-loop child) and SSH logins stay quiet. `machine/claude-notify`,
  hooked into every account; a session started before it was installed
  gets it on its next start. `CLAUDE_NOTIFY_MIN_SECONDS` changes the 30,
  `CLAUDE_NOTIFY=0` silences one shell, `claude-notify --uninstall` all.
- **One workspace per area, always the same number**, for example 1 the
  main project, 2 other client work, 3 ideas and personal, 4 browser and
  chat. Super+1…4 goes there and Super+Shift+1…4 sends the window there;
  Super alone shows every workspace at once; a three-finger swipe moves
  between them. Alt+Tab lists this workspace's windows, each terminal on its
  own, and the dock shows this workspace's apps. `machine/workspaces.sh`;
  `machine/workspaces.sh undo` puts the previous keys back.
- **Within a workspace, tile instead of stacking.** Super+←/→ for halves, a
  window dragged into a corner for a quarter: four sessions in view at once.
  One terminal window per project and a tab per session: Ctrl+Shift+T opens
  one, Alt+1…9 jumps to one.

## A spare machine runs one-off work, started by hand
An old laptop at home can take a heavy job off the one you carry: a long
Claude run, a full test suite, a one-time copy. Only when **you know it is
plugged in and has power** at the moment you start it, and only for work a
person starts and a person checks afterwards.
- **Nothing recurring or automatic on it**: no scheduled backups, syncs, CI
  runners or always-on demo links. A power cut, a dropped Wi-Fi or a
  suspend makes them fail quietly, and the first anyone hears is the day the
  result was needed. Those belong on a host that stays up, with the alerts in
  `unattended-job-alerts.md`.
- **Before starting:** it is on charger
  (`cat /sys/class/power_supply/A*/online` prints 1), its Wi-Fi works, and it
  answers over SSH. Start the job inside `tmux`, so a dropped connection
  doesn't kill it.
- **The Wi-Fi router usually has no battery,** so a power cut ends the
  network at once, while the laptop runs on. Checks for power and Wi-Fi
  before and during a run are being tested: `work/W8-spare-machine-power-and-wifi-checks.md`.
- **Afterwards a person reads the result.** A run that stopped half-way is
  continued as `feature-loop.md` says for a cut-off child, never assumed done.
- **Its own logins.** Sign the spare machine into Claude, GitHub and the rest
  on the machine itself. Copied login files are only for a laptop that
  replaces the old one: two machines running on one copied login can sign
  each other out.
- It runs `machine/install.sh` too, so its runs also survive the lid and
  idle. Reach it the same way from anywhere (a private network such as
  Tailscale), SSH by key only.

## Where these rules came from
1. The records app's 001/T1 (2026-12-01): a husky hook's uncapped `jest --onlyChanged`
   started 21 workers, filled RAM and swap, and the kernel killed one of
   the owner's Chrome tabs, a python3 and two workers; the hook then hung
   on its lost worker.
2. The records app's 006/T1 (2026-12-16): the parent's prompt added the flag; 20
   workers and the owner's MongoDB (10 GB) filled RAM and swap, the kernel
   killed five Chrome tabs and VS Code but never a worker, and the laptop
   hung for 30 minutes until it was restarted.
3. The records app's 001/T10 (2026-12-01), fetching the FHIR validator and its
   packages.
4. The records app's 001/T1 (2026-12-01): the error's first lines named Bitbucket's
   move, while a session on 30 Nov blamed the SSH agent and its handoff
   passed that on.
5. 2026-11-28: an Android phone's udev rule failed from `!`, then went in
   through `pkexec`.
6. 2026-12-23: a school's back office, 26 test files at once with pools of
   10. Five unrelated tests failed, then two; nine at a time took the same
   48 seconds and passed.
