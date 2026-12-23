# Where a project's files go

A machine with many projects fills up with files that belong to one of
them and say so nowhere: a database copy in the home folder, a PDF in
Downloads, a work folder left from a feature that shipped months ago.
Nobody can find them, nobody dares delete them, and the ones that hold
secrets or people's data are forgotten where they lie. [1]

## The shape
Two folders per project, side by side, so they sort together:

```
<project>/            the code or the spec repo, as it is
<project>-files/      everything that is not code; never in git
    README.md         what is here, and what still lies elsewhere
    moves.log         what was moved here, from where
    documents/        PDFs, sheets, designs, mails
    private/          database copies, keys, server files (mode 700)
    work/             temporary work folders, one per feature
```

And one index for the machine, a `README.md` at the top of the projects
folder: a row per project with what it is, its two folders and its remote.

- **Beside the repo, not inside it.** Inside, even git-ignored, the
  project's own tools walk through them (test runners, linters, a
  workspace's package search), and one wrong ignore line publishes a
  database copy.
- **The main folder never moves.** Paths to it are saved in many places:
  linked worktrees, Claude's memory (kept per folder), scripts, running
  sessions.
- **Anything with a secret or a person's data goes in `private/`,** and
  the README says what it is and who decides how long it stays. Name a
  secret's file there, never its value.

## Rules for a session
- **Before writing a file outside a repo,** pick its project's
  `<project>-files/` folder. Never the home folder, never loose in the
  projects folder. What only this session needs goes in its scratch folder.
- **A new kind of file, or a new project, gets its README line** in the
  same step that makes it.
- **A new worktree goes in `<project>-files/work/<feature>/`.** The
  session that merges the feature removes it, or lists it for the owner
  in its report. A worktree already standing elsewhere stays there until
  its feature is done.
- **A download meant for a project** is moved into `documents/` once it
  is used, not left in Downloads.

## Tidying a project that is already scattered
One project at a time, and never one that a running session is using.
1. Look, without moving: names and sizes in the home folder, the projects
   folder, Downloads and Documents; `git worktree list` in each repo.
2. Search for who names each path before it moves: the repos, scripts,
   shell settings, a build's signing settings. `fuser` shows a file open now.
3. Show the owner the list, from and to, and wait for the yes.
4. Move, and compare the contents' checksum before and after. Write each
   move in `moves.log` with the command that undoes it.
5. Correct the documents that say where things are now. Logs of past work
   keep the old path: they say what was true then.
6. What cannot move yet goes in the README under "Still in other places",
   with the reason.

**Measure what fills a work folder before removing it.** Often it is a
build cache, which can go at once while an unmerged branch keeps its
folder: Angular's `.angular/cache`, Next.js's `.next/cache`, Gradle's
`build/`. Check that git ignores it and that no build is running. Look
also for a `node_modules` that is a link: the folder it points at stays
as long as another borrows from it. [2]

A worktree is not moved or deleted as a plain folder: use
`git worktree move` and `git worktree remove`, after `git status` in it is
clean and its branch is merged. One holding a submodule is never moved
(`side-sessions.md`).

## Where these rules came from
1. 2026-12-23: one laptop with some thirty projects had about 60 leftover
   work folders (64 GB) and loose files in four places, among them what
   looked like an unencrypted copy of a health app's live database, eleven
   months old. The owner asked for a fix after a session had just made
   one more loose folder in the home folder.
2. 2026-12-23: ten web work folders of one Angular project held 40 GB, 38 of
   it `.angular/cache`, 17 in one folder. Three of the ten borrowed their
   libraries from a fourth.
