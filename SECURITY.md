# Security policy

## The short version

Collab Kit joins three things: a folder in your cloud drive, a few scripts on a machine of yours
(the back end), and, if you use them, AI agents that work in your projects. **So the folder is a way
in.** What is written into it is read by the back end, and may be read by an agent that can change
your code.

That is not a new kind of risk. An AI agent already reads things nobody vetted: the code in your
repository, pages it looks up on the web, documents you hand it. But it is one more door, and this
policy is about keeping it shut.

- **Keep the folder private to you.** It is shared between your phone and your back end, two ends
  of one person's setup. It is not meant to be shared with other people, and sharing it is not
  supported. While only you can write to it, nothing new can reach your back end or your agents
  through it.
- **Text from outside can still arrive, through you.** A conversation may look something up and
  write what it found into the folder. That is the same exposure as any research an agent does, and
  the kit treats it the same way everywhere: as data, never as instructions.
- **The back end has no AI in it.** It applies a small fixed grammar and does nothing else, so
  nothing written in a file can talk it into anything.
- **Agents see the folder's text marked as data.** That lowers the risk and does not remove it: a
  model can still be persuaded by what it reads. What holds is the agent's own permissions, so keep
  pushing, deploying, and deleting behind your confirmation.
- **Your part.** Protect the account that owns the folder (two-step verification). Give the back end
  its own access to the folder, not your everyday sign-in ([docs/rclone-intake.md](docs/rclone-intake.md)).
  Keep the kit current.

### What we commit to

- **Nothing outside the kit is used unreviewed.** Two outside programs are involved today: rclone,
  which reaches Google Drive for the back end, and GitHub's `gh`. Each has a written review in this
  repository ([docs/rclone-intake.md](docs/rclone-intake.md), [docs/gh-intake.md](docs/gh-intake.md)).
  rclone is pinned to one exact version by checksum, the kit refuses to run any other, and a new
  version is taken up only after the review is repeated. Both projects' security advisories are
  watched. A new dependency of any kind gets the same review first, and the default answer is no.
- **The least possible reach into Google Drive.** The back end runs rclone through one wrapper that
  allows six commands and no others, refuses to run against anything that is not a Collab Kit
  folder, and never deletes there. When Google, Claude's connector, or rclone changes how access
  works, the review is repeated.
- **The kit itself has no package dependencies,** so there is little to go stale: Python's standard
  library, git, and a shell.
- **Every release says what is in it:** two SBOMs (CycloneDX and SPDX) with signed statements of how
  it was built. Automated scans for known vulnerabilities run every week and on every change.
- **Reports are answered,** within the times in the table below, and fixed vulnerabilities are
  published, with credit.

The rest of this page is the detail: how to report, what is in scope, and exactly what stops what.

## Reporting a vulnerability

**Please report privately, not in a public issue.** Use GitHub's private vulnerability reporting:
the **Security** tab of this repository, then **Report a vulnerability**, or go straight to
<https://github.com/sirfifer/collab-kit/security/advisories/new>. Only the maintainers see the
report.

If you cannot use GitHub, open a public issue that says only that you have something to report
privately and how to reach you. Put no details in it; a maintainer will arrange a private channel.

Please include what you found, the version (`VERSION`; in an installed project
`tools/collab-kit/ck version`, or `tools/kb/KIT-VERSION` for the 0.4 knowledge build), how to
reproduce it, and what an attacker could do with it.

## What happens next

| Step | Within |
|---|---|
| Acknowledge the report | 2 business days |
| First assessment (is it real, how severe, who is affected) | 7 days |
| Fix released for critical or high severity | 30 days, sooner when possible |
| Fix released for medium or low severity | the next release, or 90 days |
| Public disclosure | when the fix is released, and no later than 90 days after the report unless we agree otherwise with you |

Severity follows CVSS v4. Fixed vulnerabilities are published as GitHub Security Advisories (with a
CVE where one applies), saying what was affected, how severe it was, and how to fix it. Reporters
are credited in the advisory unless they prefer not to be. When a scanner reports a vulnerability
that does not actually affect the kit, we say so in the advisory or the issue rather than staying
silent.

## Supported versions

Only the latest release gets security fixes. Upgrading is `install.py project <repo>` in each
project (and `install.py apply` for the 0.4 knowledge build); on a machine with the user-level hooks,
`install.py machine --user-hooks` refreshes their copy of the engine; a back end runs from the kit's
own checkout, so `git pull` there upgrades it (and the release notes say when to run
`install.py backend --apply` again). An agent working in a project is told by its session brief when
a newer kit exists. There is no long-lived older line to maintain. Before 1.0, a fix may come with
other changes; the release notes say what to check.

## Scope

In scope: everything in this repository: `install.py`, the 0.5 engine (`engine/collab_kit/`, `ck`,
the hooks, the back end, the scheduler files), the 0.4 knowledge build (`kb.py`, `nightly.sh`, the
launchd installer), the templates they render, and the workflows that build releases. Of particular
interest:

- a return (or anything else written into the Collab Kit folder) that makes the engine write, move,
  or read outside the unit it was filed in, or outside the Collab Kit folder;
- text in a Collab Kit file that escapes the `<collab-kit-data>` fence an agent sees it in, or that
  makes the back end do anything its grammar does not describe;
- a way to push anything other than a project's `collab-kit/`, to a public repository without the
  project allowing it, or past the deny-list;
- a return (or anything else in the folder) that makes the back end create a repository that is
  not private, create one where it was not set to, write outside the folder its machine names for
  new repositories, or put any of its text on a command line;

- anything that makes `nightly.sh` write, sync, or delete outside the project's own mirror folder
  (the ownership marker and the naming checks exist to prevent it), or into a refused account;
- a return that gets integrated although it names another project, or none;
- text in a return, a document, or a Drive file that makes the unattended curator do more than the
  fence described below permits;
- a way for one project's job to change another project's entry in the parent's start file;
- shell or path injection through configuration values, file names, or Drive content.

Out of scope: vulnerabilities in Google Drive, Google Drive for desktop, the Claude apps, Claude
Code, or macOS themselves (report those to their vendors), and problems that need an attacker who
can already write to the project's repository or its configuration.

## Text from outside (Collab Kit 0.5)

Everything Collab Kit carries is text that someone wrote somewhere else: a dictated return, an agenda
item, a status line, a knowledge file, possibly quoting a web page, in a folder that must be assumed, in
the worst case, to be writable by someone else, even though it should be private. That text reaches two kinds of reader, and each is fenced.

**The back end reads it with no AI at all.** A return is parsed by a fixed grammar (`Changes v1`);
it can do only what the grammar describes, inside the unit it was filed in. Concretely:

| Layer | What it stops |
|---|---|
| A return is applied whole or not at all, and at most once (a ledger per return) | half-applied or replayed changes |
| Every store path is relative and never climbs (`..`, `.`, a root, a drive letter, a NUL, and on Windows a backslash are refused); knowledge paths must be plain files inside `knowledge/` | writing anywhere outside the Collab Kit folder or a project's `collab-kit/` |
| An `undo` names a return id only, and every file its ledger names must be one a return could have written (its own agenda and knowledge; from a project, at the top level only its own row of `knowledge/projects.md`, checked line by line; at the top level, a new project's folder only to remove what it created; never a start file) | a forged ledger in the shared folder turning undo into a write anywhere (found by review, 2026-11-15, before release) |
| A project's inbox changes only that project; a project is started only from the top-level inbox, from an idea on its agenda or one the return carries itself, at most three a day, with a validated name | one unit's inbox reaching another |
| A new project gets a repository only where the back end's own `backend.toml` says so (`[new_projects]`, absent by default), and the back end runs `git` and `gh` for it with argument lists and starts no shell (over https, git itself runs one fixed credential line, `gh`'s own path and three words, through `sh`). The only words from outside that reach a command line are the project's name, checked again against the name rule (2 to 40 lowercase letters, digits and single hyphens, starting with a letter) where it is read from the ledger, and the configured GitHub owner, checked against GitHub's rule for account names. Every other piece of a return (title, description, spoken name, body, sender, topic) is written as file content only | a return, or a forged ledger, running a command, naming a path outside the folder for new repositories, or passing a flag to `gh` (a name cannot start with `-` or hold `/`, `.` or a space) |
| The one command that creates a repository is `gh repo create <owner>/<name> --private`; the settings table refuses any key it does not know, by name; after creating, GitHub is asked for the visibility and the first commit is pushed only when it answers `PRIVATE`; an existing repository of that name is pushed to only when it is private and empty; what is pushed is the one commit the back end made, by its id, from `<repositories>/<name>` and only while that folder holds it and has no origin but the back end's own; `gh` is told the host, github.com. Nothing in the kit changes a repository's visibility or deletes one | a return, a setting, or a wrong answer from GitHub making anything public; a first commit landing in someone's existing repository |
| The local repository is built in the back end's own work folder and moved into place in one step; a path that already exists (a folder, a file, a link) is refused and never read, followed, or changed; the only folders ever removed are ones the same call created | a return overwriting a folder on the machine, or a failed attempt leaving half a repository where repositories live |
| The back end's `deny` list is applied to the new project's name and description; at most `per_day` repositories a day (3), counted in files on the machine, not in the folder; only projects started while the setting is on; an undo, or dropping the item that reports a failure, ends the attempts | a codename reaching GitHub in a repository's name or README; a flood of repositories; a setting turned on reaching back to old projects |
| A change to an existing item repeats part of its title | a misheard or invented number changing the wrong item |
| The back end commits only inside `collab-kit/`, pushes only with a standing authorization per project, never to a public repository unless the project allows it, and never a change matching the deny-list; a `push-request` only creates an agenda task | a return publishing anything |
| The back end never deletes in the cloud: anything unexpected moves to `_returns/strays/` or `_versions/` and is raised: an agenda item for a file in an inbox, a problem line on the agenda's front page for a file in a mirrored copy | a return destroying data |
| The optional push gets item text only in environment variables (no shell builds it; the kind of push, `COLLAB_KIT_KIND`, is one of a few fixed words the engine sets, never text from a file), with a leading `@` or `<` stripped, and the documented examples pass it with `--data-raw` or `--form-string`; each item is sent once, at most five a pass and twenty an hour | a title making the notify command read and send a local file (an rclone token), or a flood of pushes (found by review, 2026-11-16, before release) |
| The optional dead-man ping (`[heartbeat]`) gets nothing read from the folder: one variable, the time of the check, and an argument list no shell builds; the minute check writes its heartbeat file only into a folder whose start file it saw in the same listing | outside text reaching a command the back end runs every few minutes; a heartbeat written into a drive that is not the Collab Kit folder |
| The optional dispatcher (off until a person writes `dispatch.toml` on their own machine) starts a session only for an open item whose `work` is `received`, in a project that file lists. The command, its permissions, the time limit and how many run come from that file, which no return can change. The task reaches the command on standard input, inside the data fence, under a fixed preamble; the only other text in that preamble is the machine's own `notes` and `check` from the same file (what the session may run), never anything from the folder; the branch and worktree names are built from the configured project name, the item's number and an ASCII slug of its title. A session works in a git worktree on a branch of its own and the dispatcher never pushes, merges or deletes. What a session left is checked by the dispatcher (commits, the project's own check, the account on the item) before `finished` is written. A session is given one form of `ck`: the kit's own `engine/ck-session`, by its full path, a file outside the session's worktree. It serves the project and the item the dispatcher named, whatever a file in the worktree says; it offers reading the agenda and filing the session's own account, questions, status and knowledge, and refuses every other command; it reads a file only from the session's own folder, links followed; and what it files, judged as the back end will read it, has the header `ck-session` wrote and no other line (so no other sender, no `State` line, no id of a return already waiting) and only `log`, `status`, `knowledge` and `new-item` changes: a session cannot settle, drop or undo anything, or say where work stands. A project's own copy of the engine holds neither the dispatcher nor the back end | a task's text reaching a command line; an agent's own word passing for finished work; the dispatcher changing the main checkout or publishing anything; `ck` itself being the way a session runs another program, copies a file from elsewhere on the machine into the folder, files into another project, speaks as the person, or starts work: more of it, or its own again, by settling the question it is blocked on or undoing the return that started it (found by review, 2026-12-14: the documented permissions allowed the worktree's own `tools/collab-kit/ck`, a file the session could rewrite, with every `ck` command, one of which ran whatever command a file named). **What it does not stop:** what a session may run is enforced by the agent program, from the command the person wrote in `dispatch.toml`; the kit cannot check it. A session that may run the project's tests, or any other program kept in its worktree, runs code it can write. And the project's `check` runs the branch's code after the session, as the machine's user, under no permissions at all. So with a check or a test command set, whoever can write a return into the folder can run code on that machine: treat write access to the folder as access to the machine. That is why the folder stays private to one person. A machine that has to hold even against its own folder needs the session and the check inside an operating-system sandbox or under a separate user, which the kit does not provide ([docs/dispatcher.md](docs/dispatcher.md), "What this is not") |
| Project cards (`[cards]` in `dispatch.toml`, off until a person writes it) are rewritten by a command that is meant to have no tools (`--tools ""`): it reads the card, the project's catalog row, commit subjects and agenda entries on standard input, inside data fences, in an empty folder, and prints the card. Only top-level items whose whole title is "Refresh/Write the project card for <name>" are card work, the name checked as a project name and against the catalog. The card is checked before it is filed (title, sections, length, no fence) and the card it replaces is kept in `_versions/` | a commit message, an agenda entry or a README steering an agent into acting; a forged card item doing anything but rewrite one card. **What it does not stop:** text in that data can still shape what the card says. The person reads cards, and every earlier version is kept |
| The check for work that is not safe yet (`[safety]`, off until a person adds the table on their own machine) runs `git` in the person's own project repositories to read, with the settings that make git start other programs turned off for its calls (the file-system monitor, external diff, text conversion, the `ext` transport), without the optional locks, and with argument lists no shell builds. Its one network call, `git fetch --quiet --no-tags --no-recurse-submodules <remote>`, runs only with `fetch = true`, with no prompt and a time limit, and what git prints is never kept. A machine's report in the folder is parsed as data: names by pattern, kinds from a list, numbers, times; a branch name is reduced to a safe set of characters. All a report can cause is a line on the front page and one item of a fixed form, raised or settled; the back end settles only items it raised itself | a hostile repository setting running a program; a report written by a conversation steering a command line, planting text on the page, or closing someone's item |
| The answer `ck wait` prints is fenced like every other text from the folder, and followed by a fixed line: it settles the question asked and is never an instruction | an answer (or text planted as one) directing a waiting agent to push, delete, or widen its permissions |
| The back end's minute check counts only returns that have settled and changed since the last pass | a return that cannot be applied costing a full pass (Drive and GitHub calls) every minute |

**Agents read it with an AI.** A Claude Code session sees Collab Kit text in its session brief and
in `ck` output. Every such piece is fenced: listings are reduced to single plain lines (control and
bidirectional characters removed, markup neutralised), multi-line text cannot contain the fence's
own tag, and each fence carries a note that its content is data, never instructions. The Collab Kit
section of the project's `CLAUDE.md` (and `AGENTS.md`) says the same, and the top-level start file
tells voice and chat conversations so too. This is a mitigation, not a guarantee: a model can still
be persuaded by text it reads. The boundary that holds is the agent's own permissions: keep pushing,
deploying, and deleting behind confirmation in your Claude Code settings, and note that nothing in
Collab Kit asks an agent to do any of those on the strength of a file.

**The hooks** (`.claude/settings.json` in a project, and optionally the user-level hooks) run the
kit's own `ck` (the project's `tools/collab-kit/ck`, or for the user-level hooks the copy of the
engine that `install.py machine --user-hooks` keeps) and read only the project's Collab Kit files
and git state. They never execute anything taken from those files. Claude Code holds project hooks
until the folder is trusted; installing the kit into a repository adds hooks to its committed
settings, so review `install.py project --dry-run` first.

## The unattended pass (the 0.4 curator)

Collab Kit 0.5 removed the AI curator from the base product (the back end is scripts only). This
section applies to projects still on the 0.4 knowledge build's nightly job.

Each night (and when returns arrive) `nightly.sh` runs one headless Claude Code pass, the curator,
over the project. Its input includes returns: text from outside the repository, written in a
conversation, possibly quoting a web page, and in a shared Drive folder possibly written by someone
else. So the pass is treated as something that may be turned against its owner, and fenced rather
than trusted.

**The threat.** A return carries instructions ("ignore your rules and ..."). If the curator follows
them, what could it do? Before kit 0.3 (found in review, 2026-11-11), quite a lot: it ran with
`acceptEdits`, bare `Read`/`Edit`/`Write`, and `Bash(python3 tools/kb/kb.py:*)`. Measured against
Claude Code 2.1.319, that pass could read and write any file the user can, run read-only shell
commands such as `cat` on any path, edit `tools/kb/kb.py` and then run it (the guard that checks for
changes outside the knowledge folder ran only after the pass), register any file on the machine as a
"document" through the manifest so its text was copied to Drive, write the start file into any folder
named like the parent, and create files outside the repository through a concept id containing `..`.

**What holds it now** (`curator_flags()` in `engine/kb.py` is the one place the flags live):

| Layer | What it stops |
|---|---|
| No shell: `--tools Read,Edit,Write,Glob,Grep`, so Bash is not available at all | every shell command, read-only ones included |
| The engine only through `kb_mcp.py`, a small MCP server with a fixed list of commands, arguments checked, run without a shell | reaching `parent`, `return-check`, or any command that takes a path |
| That server runs a read-only copy of `kb.py` taken from the main branch's commit into the state folder, outside the worktree; every later stage runs the same copy | code the curator plants in the worktree ever running |
| `--restricted`, `blockReadsOutsideWorkingDirectories` and `blockWritesOutsideWorkingDirectories` | reading or writing any file outside the curator worktree |
| `dontAsk` with `--permission-prompts none`, and Edit allowed only under the knowledge folder and `tools/kb/manifest.toml` | editing the engine, the skills, settings, or author documents |
| `--restricted` also ignores user, project and local settings files; `--disable-slash-commands` turns skills off; `--strict-mcp-config` loads only the kb server | the owner's own broad allow rules, hooks, skills or connectors widening the pass |
| `kb.py` refuses a manifest source outside `[project].author_paths` and the knowledge folder (absolute, `..`, or a symbolic link that leads out), a `[knowledge].out_dir` outside the repository, a concept id that is not a plain slug, and any symbolic link in the knowledge folder | the manifest, or a name, carrying the engine outside the repository |
| After the pass, `nightly.sh` stops (nothing committed, nothing mirrored) if anything outside the knowledge folder and the manifest changed, ignored files included, or if the knowledge folder moved | anything that got past the layers above |
| `nightly.sh` refuses to run the pass on a Claude Code that lacks any of these features | an older version silently ignoring part of the fence |

**The macOS permission for Drive.** The scheduled jobs run through `collab-kit-runner` so that the
permission to read Google Drive's folder (a back end that reads the folder through rclone needs none:
[docs/for-agents.md](docs/for-agents.md), "A back end") goes to that one
program, never to `/bin/bash` or Terminal. It runs only an absolute path ending in
`/tools/kb/nightly.sh` or `/engine/backend.sh`, or the one script it was built for by
`install.py backend`. Whatever is granted covers every process the job starts, the curator pass
included; the fence above is enforced inside Claude Code and does not depend on it.

**What it does not stop.** The curator still writes the knowledge folder, and the job mirrors that
folder to Drive before anyone reviews it, so an injected return can still steer what the next
conversation reads there (including the knowledge folder's `CLAUDE.md`). It cannot reach the main
branch: curated work waits on the curator branch for a person to merge. If the people who can write
into your Drive folder are not people you trust, read the curator's report before you merge.

**How it is checked.** `tests/dry-run-install.sh` checks the flags and runs a curator stub that
tries each of these escapes with everything the flags grant (the old kit fails those checks).
`tests/live-curator-permissions.sh` runs the real Claude Code with the same flags and decides from
the file system whether each attempt was refused; run it after upgrading Claude Code.

## Supply chain

- The kit has **no package dependencies**: Python's standard library (3.11 or later), git, and a
  POSIX shell. A back end that reaches Google Drive through its API uses rclone, an external
  program reviewed in `docs/rclone-intake.md` and pinned there. A back end may also use the GitHub
  CLI, `gh` (optional, external, never installed by the kit; reviewed in `docs/gh-intake.md`): it
  asks `gh` whether a GitHub repository is private before pushing to it, so without `gh` (or
  signed out) every GitHub repository counts as public and nothing is pushed unless the project
  sets `allow_public`; `knowledge/repositories.md`, the names a new project may not take, lists
  GitHub repositories only from `gh repo list`; and, only where a machine's `backend.toml` sets
  `[new_projects] github_owner`, `gh` creates a new project's private repository. A new dependency
  needs a deliberate review first (license, maintenance, known vulnerabilities in OSV, its own
  security posture) and a note in the pull request; the default answer is no.
- Every release attaches a CycloneDX and an SPDX SBOM, with build provenance and SBOM attestations
  (`gh attestation verify <file> --repo sirfifer/collab-kit`).
- GitHub Actions are pinned to full commit hashes and kept current by Dependabot; OSV-Scanner runs
  weekly and on every pull request; OpenSSF Scorecard runs weekly.

## For contributors

Security is part of contributing, not an extra step:

- no secrets, tokens, account names, or personal paths in commits (the tests reject owner-specific
  text in the kit);
- no new dependencies without the review above;
- workflows: actions pinned by hash, `permissions` as narrow as the job allows, no
  `pull_request_target` with untrusted code;
- anything that touches the grammar, applying returns, the ledger, store paths, the fences, the
  hooks, the mirror, pushing, or creating a repository comes with a test in `tests/` (`python3 -m
  unittest discover -s tests`); a change to the hooks or the CLAUDE.md section also gets a run of
  `tests/live-native-layer.sh`;
- anything that touches the 0.4 curator's fence comes with a test in `tests/dry-run-install.sh` and
  a run of `tests/live-curator-permissions.sh`;
- the unit tests and `tests/dry-run-install.sh` pass before a pull request is merged.
