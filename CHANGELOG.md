# Changelog

## Not yet released

**A session the dispatcher starts gets a `ck` of its own, and the pages say what holds.** A review
found that the permissions documented for a session allowed `tools/collab-kit/ck` with every one of
its commands, from a file in the session's own worktree. `ck` could run another program, read any
file on the machine into the folder, file into another project, or pass a return off as the
person's. Now a session is given `engine/ck-session` from the kit's own checkout, by its full path:
it reads the agenda and files the session's own account, questions, status and knowledge, for the
project and item the dispatcher named, and reads files only from the session's folder. A session's
return holds `log`, `status`, `knowledge` and `new-item` lines under the header `ck-session`
writes: it cannot send work out, say where work stands, name another sender, or settle, drop or
undo anything. No form of `ck` files a return over one that is already waiting under the same id. A project's copy of
the engine no longer holds the dispatcher. Top-level work has no `ck` and says so in its commits.
**If you run a dispatcher, change its command** ([docs/dispatcher.md](docs/dispatcher.md)): allow
the full path of `engine/ck-session` where it allowed `tools/collab-kit/ck`, add
`--settings '{"disableAllHooks": true}'`, and say the new path in `notes`. A dispatcher whose
command still names `tools/collab-kit/ck` (or the kit's own `engine/ck`) starts nothing and says
why in its log; sessions that already ended are still checked, the work waits as `received`, and
the back end says nobody started it.
[SECURITY.md](SECURITY.md) and the dispatcher's page now say plainly what this does not stop: a
session that may run the project's tests, and the project's `check`, both run code the session
wrote, so write access to the folder is access to that machine.

**A test no longer fails on dates that contain an 8.** One of the tests for work that is not safe
yet checked that no total was said by looking for the digit 8 anywhere in a line that also carries
a date; it failed on 2026-12-18. It now checks for a count.

**The dispatcher works on Windows (W-072).** On Windows `os.kill(pid, 0)` does not check a process:
it ends it. So each dispatcher run stopped every session still running, and a second run's lock
check stopped the first run. The dispatcher now asks Windows whether a process runs (`OpenProcess`
and `GetExitCodeProcess`, through `ctypes`). The time limit used `signal.SIGKILL` and `os.killpg`,
which Windows does not have; there it now ends the session's whole process tree with the system's
`taskkill /T /F`, then `proc.kill()` if that fails. POSIX behaviour is unchanged. The dispatcher's
tests now stop every session and agent they start before removing their temporary folder (a
sleeping test agent had outlived its test by ten minutes on every system).

**The pages and the pictures say how the kit works today.** No behaviour changed. The README gains
three sections, each with a picture: work you send out and what comes back
(`docs/images/work-sent-out.svg`), work that is not safe yet (`work-not-safe-yet.svg`), and one
project, one place (`where-a-thing-goes.svg`). It names project cards, lists what works by what a
person needs set up for it (the folder alone, a back end, agents in repositories), and no longer
says that starting an agent's session is not built: a dispatcher does that, and what is not built
is merging and pushing on a spoken yes. Four of the five older pictures are redrawn in the same
style, as small scenes of the real mechanism (a person talking on a walk, the folder and its files,
a machine that stays on, an agent in a repository, a phone), each 480 wide so it reads on a phone;
`how-collab-kit-works.svg` was 640 wide and is now a tall 480. The fifth,
`only-what-the-talk-needs.svg`, gains the project's card on the way in. `docs/how-it-works.md` has a step 8
(work you sent, and what comes back, with the five states) and a section on work that is not safe
yet, and lists `work` in the grammar; `docs/folder-structure.md` shows the front page with every
section the back end writes, the `work` and `blocks` fields of an item, and project cards;
`docs/setup.md` names `ck safety`, the laptop's report, the `[cards]` table and the dispatcher.
Three pages still called the folder `Collab Kit`: it is `collab-kit`.

**Work that is not safe yet (DESIGN-0.5 section 33).** A survey of the author's two machines on
2026-11-29 found three projects' main branches not pushed, one diverged from its remote, one
repository with no remote, a clone 187 commits behind, 15 working branches on a laptop that were on
no other disk, and a dispatcher session's commits that had sat on a local branch for four days.
Nothing in the kit said any of it. Now the kit finds such work, says it in one place, and says it
again until it is safe. It only reports: nothing is pushed, merged, deleted or rewritten. Off until
a person turns it on for their own machines.

- **The check** (`engine/collab_kit/safety.py`). For each project's repository on a machine:
  commits on the main branch that its remote lacks, main behind or diverged, branches whose commits
  are in no remote, branches on a remote and not merged, tracked changes left uncommitted for a day
  (in every worktree), and no remote at all. A branch whose work reached main by a squash, a rebase
  or a cherry-pick is not said (judged by patch, never by writing an object). `git fetch` is a
  setting (`fetch = true`), bounded in time, and a repository that cannot be fetched is said.
- **On the back end's machine**, a `[safety]` table in `backend.toml` makes it a step of the full
  pass, every 30 minutes: it wakes by itself, so on a folder where no return arrives the minute
  check makes a full pass when the check is due. **On a machine with no back end**, a `[safety]` table in its
  `config.toml` (`install.py machine --safety-name <name> --safety-root <folder>`) makes the session
  hooks run `ck safety report` in the background; the findings reach the folder as a return. Each
  machine's report is `knowledge/work-not-safe/<machine>.json` at the top level.
- **One place says it.** The front page has "Work that is not safe yet", by project and machine,
  the oldest first, at most eight lines, with when each machine last reported. A session's brief
  says when its checkout's main is behind its remote ("pull before you start"), what here is not
  pushed, and what another machine holds for the project. `ck safety` checks one repository in full.
- **It is said until it is done.** Work on one disk only, seen for a day, gets one agenda item for
  its project and machine ("push, merge, or drop"), in that project's agenda, at importance 2;
  after three days it is counted in one line at the end of the front page's Critical, for all
  projects at once; with `[notify]`, one push a day covers all open items, and one more goes out
  when that line first appears (`COLLAB_KIT_KIND=unsafe`), inside the existing limits; the back end
  settles each item when the work is safe. If you settle or drop it yourself, it is not raised
  again for the same work.
- **One line in Critical, not one per project** (W-081, 2026-12-03). The first version, live on the
  author's back end from 2026-11-30, raised each item to importance 1 after three days and pushed
  each one daily. Three days later Critical held 34 lines, 27 of them unsaved branches, and a voice
  conversation asked "what's pressing?" read them all before any real decision. Now the items stay
  at 2 and Critical has one line for them ("N projects hold work that has been on one machine only
  for 3 days or more"); the pushes are one for all. The back end sets each item the first version
  raised back to 2 on its next pass, once, and logs why on it; one you set to 1 again stays there.
- The start file tells a conversation to say the block, ask, and record the answer on the item, and
  never to say a push happened because of a spoken yes: acting on the answer (agenda W-015) is not
  built. A folder gets the text with `install.py top <folder> --replace-start`; a project gets the
  new line of its `CLAUDE.md` section with an upgrade.
- Not tried on a second real machine yet; capability C-31 is not walked.

**Fixed: the back end's clone on Windows.** A pass over a repository-homed project failed with
"core.symlinks has multiple values" when git had already written that option into the clone (git on
Windows does, when no system configuration sets it). The back end now replaces every value. Found
on CI after the first push of the test isolation of 2026-11-25; `tests/test_backend.py` covers it.

**One project, one place (DESIGN-0.5 section 32).** A read of the author's own folder on 2026-11-29
found 15 of the 30 returns applied at the top level, and 9 of its 14 items, were about one project,
nearly all of them work on Collab Kit itself. Work filed there is seen by no one working on the
project and started by no dispatcher. The start file said where a thing goes in three places, in
three wordings, and nothing said what to do about a project that has no folder.

- The top-level start file has one section, "Where a thing goes", and the others point to it: about
  exactly one project with a folder, that project, always (the kit itself included, when it is one
  of the person's projects); about one project with no folder, stop and ask before anything is
  written; about several or none, the top level. The project start file, the inbox README and the
  Collab Kit section of `CLAUDE.md` and `AGENTS.md` (a new rule 7, "This project only") say the same.
- The front page lists open top-level items that name a project which has a folder ("At the top
  level, but about one project"), so the next conversation moves them. It only reports: the back end
  still applies a top-level return as written.
- A session's brief says first, in capitals, when the Collab Kit folder can be read and has no folder
  for the project, and tells the agent to stop and ask. Until now that read the same as an
  unreachable folder. `ck items` and `ck show` say which of the two it is.
- A folder gets the new start-file text with `install.py top <folder> --replace-start`; a project
  gets the rest with an upgrade.

**What a person asks to be done is sent to be done, and every project has a card (DESIGN-0.5 section
30).** Found the hard way: project cards asked for on 2026-11-15 and 2026-11-22 were never made. Both
returns were tasks written with `new-item` lines and no `State: dispatched`, so they became items with
a title and nothing else, which no agent was ever asked to do and no alarm watched.

- A `Type: task` return from the person is work sent out, with or without `State: dispatched`.
  `State: staged` still holds it. Its `new-item` task lines are the work (`work = "received"`), so no
  second item is made; with none, one item carries the whole return, as before. Returns from agents
  and sessions, and decisions and notes, stay records.
- A `new-item` with no body of its own carries the return's text, quoted: no item is only a title.
- `new-project` writes the project's first card, `knowledge/project-cards/<name>.md`, from what the
  talk worked out (template `project-card.md`), and never replaces one already there.
- The front page lists projects in `knowledge/projects.md` that have no card, on every full pass.
- Cards keep up with their projects: every full pass measures the commits (in the project's local
  repository under `local_roots`) and agenda entries since each card was written, and lists the
  cards that are behind. A new optional `[cards]` table sets the thresholds (`commits = 15`,
  `entries = 8`) and, with `send = true`, sends the refresh out as work. A card now also says what is
  in progress and what is needed next.

**Project cards are rewritten when their projects move on (DESIGN-0.5 section 31).** Until now a card
that was behind was only listed: nothing did the work, because the dispatcher served no top-level
work and a session in a worktree cannot write the folder's knowledge.

- With `[cards] send = true` in `backend.toml`, each card that is behind, and each project without a
  card, is its own item at the top level ("Refresh the project card for garden", "Write the project
  card for orchard"), at most `[cards] open` (3) open at a time.
- A dispatcher with a `[cards]` table in `dispatch.toml` does that work: it gathers the card, the
  project's catalog row, its commits and its agenda entries since the card, runs the configured
  command with all of it on standard input (meant to have no tools: text in, the card out), checks
  the card that comes back (its title line, every section kept, not much shorter, no data fence), and
  files one return with the card, the work state, and the item settled. The card it replaces is kept
  in `_versions/`. A card that fails the checks is not filed, and the item says why.
- Commits are counted on origin's branches too (as this machine last fetched them) when origin
  belongs to one of `[cards] owners`: work pushed from another machine counts even where this clone's
  own branch is behind. A third-party clone still counts only its local branches. The kit never fetches.
- A catalog row can name a card filed under another name: "its card is `name`" (two folders whose
  names differ only in case cannot both have a card on a Mac), and a repository is found by its
  exact name.
- Routine card work is quiet: started or finished card work is not pushed, and card work waiting for a
  dispatcher is said on the page only after `[cards] unstarted_hours` (24). A failed card is pushed and
  raised, waits for the person, and does not hold one of the open places.

**Starting a project cold (DESIGN-0.5 section 29).** "Create a new project", said with no talk before
it, now has its own words in the top-level start file: the conversation asks for a name and what
the project is about, nothing else, and goes on with the steps that were already there. The setup
(where the project lives, its folders, its agenda, its start file) is automatic: the start file
tells the conversation not to ask about it or have it confirmed. No change to the engine or the
grammar. A folder gets the new text with `install.py top <folder> --replace-start`.

**Folder names are lowercase (DESIGN-0.5 section 28).** The Collab Kit folder is `collab-kit/` (it was
`Collab Kit/`), and the checkpoint folder in every unit is `wip/` (it was `WIP/`). The start files,
the README, the docs and the diagram use the new names.

- Nothing breaks: checkpoint notes are read from `wip/` and from a folder still named `WIP/`, and a
  return may name either. `install.py top` renames `WIP/` to `wip/` at the top and in each project.
- `install.py setup` names a new folder `collab-kit`. An existing folder keeps working under any name.
  To rename yours: rename it in Drive; set `[cloud] root` in this machine's
  `~/.config/collab-kit/config.toml` to the new path (a back end that reaches the folder by rclone,
  by folder id, needs nothing); run `install.py top <folder> --replace-start` for the new start files;
  and change the folder's name in the line in each assistant's preferences.

**Work you send is tracked truthfully, and can be started and checked for you (DESIGN-0.5 section 27).**
Found the hard way: four returns sent by voice were each filed as done within minutes, and none of
the work they asked for was done. Now:

- A return marked `State: dispatched` is work sent out. The back end makes one agenda item that
  carries the whole return, quoted, with `work = "received"`. The front page has a block, "Work sent
  to agents", that says where each one stands: received, started, blocked, finished, or failed.
  `State: staged` keeps a return in the inbox until it is sent.
- A new change, `work W-012 "title" state=...`, records each step, with who and what was checked.
  `finished` is never `settled`: that stays the person's.
- Work nobody has started after `unstarted_minutes` (`[backend]`, 10), and work that failed, is
  raised at the top of the front page on every pass, and pushed once where `[notify]` is set. Each
  change of state is pushed once too. `COLLAB_KIT_KIND` gains `unstarted`, `started`, `finished`
  and `failed`: a notify command that picks by kind should handle them.
- A return that asks for nothing (no changes, not dispatched) is no longer filed without a trace:
  the unit's status file says it was received and that nothing was asked.
- New and optional: a dispatcher, `ck dispatch run`, with its own config (`dispatch.toml`). It
  starts one session per piece of sent work, in a git worktree on a branch of its own, and when the
  session ends a program checks what it left (how the command ended, its commits, the project's own
  check, the agent's account, an open blocking question) before filing `finished`, `blocked` or
  `failed`. Top-level work, and a project with no repository, run under the machine's home folder
  (`home`, by default My Collab Kit). It never pushes or merges. Not built yet: merging by a spoken yes, stopping by voice, a schedule
  from the installer, projects whose home is their repository.
- The dispatcher's first real run (2026-11-24) found three defects, fixed here. An ended session is
  now checked only after the back end has applied what the session filed (it was judged "failed, no
  account" while its account sat in the inbox). A run that checked a session starts nothing, and an
  item that still shows what it showed at its last start is never started again (one item was
  started twice). And `notes` in `dispatch.toml` (for the machine, and for a project) are told to
  each session with the project's check: a session is refused any command it was not given, so it
  has to be told which it has. [docs/dispatcher.md](docs/dispatcher.md) has a tested command; the
  bare `--permission-mode acceptEdits` of the first example does not fit a real machine.
- The tests no longer read the machine's git settings. On a machine whose own settings rewrite
  GitHub addresses, the stand-in remote was bypassed and 17 tests tried the real GitHub and failed.
- The start files tell a conversation how to send work, to say only "sent" afterwards, and never to
  say work is done unless the front page says it ended and was checked. Existing folders get the
  wording with `install.py top --replace-start`.

**Other assistants: what ChatGPT, Gemini and Mistral can do, and a test anyone can run.**
[docs/other-assistants.md](docs/other-assistants.md), from research on 2026-11-22. ChatGPT can hold a
long voice conversation with the phone locked and use Google Drive, but a write asks for approval on
the screen; OpenAI's per-account "Allow all actions" should remove that, safely if given to a Google
account used only by ChatGPT and shared on the Collab Kit folder alone. Nobody has verified it: the
page carries the test, step by step, and a new issue template, "I ran an assistant test", for the
result. CONTRIBUTING.md names running it as one of the easiest ways to help. Gemini Live cannot yet
list a folder or create a plain file; Mistral's app (Vibe, formerly Le Chat) does not yet speak back.

**Where the project stands, for contributors and on security.** CONTRIBUTING.md says plainly that the
project has one author who is also its main user: bugs and fixes are always welcome, additions that
leave the core alone are welcome, changes to how it fundamentally works are unlikely for now, and
forks are welcome. SECURITY.md opens with the short version: the folder is a way in to the back end
and to agents, so it is kept private to one person; and what the project commits to. The README
carries one badge, the tests on Linux, macOS and Windows, after a look at current practice; a pull
request template is added.

**The install has its own test: three newcomers install the kit for real.** `tests/install_walkthrough.py`
runs every command a person would type, in a home folder of its own, with only Google Drive for
desktop, the phone, and rclone simulated: Maya (the folder alone), Priya (a developer whose Claude Code
sessions take part), and Richard (a laptop, and an always-on back end reaching Drive through rclone).
It checks what each was promised, 43 checks in all, and runs with the unit tests, so CI runs it on
Windows, macOS and Linux. Run against the kit from before `install.py setup` it fails at each person's
first step. The skill `install-walkthrough` adds the half a script cannot do: fresh agents read the
pages as a newcomer would and report where they had to guess (`docs/install-walkthrough.md`).

**One command sets up a computer: `install.py setup`.** Found by walking three newcomers through the
install in a sandbox (DESIGN-0.5 section 26). It finds the Google Drive folder that Drive for desktop
shows, asks which account and your name, creates the Collab Kit folder (or keeps the one there), records
this computer's settings, puts the kit into each `--repo`, and ends with the exact line to paste into
the Claude app. Every question has a flag, for agents. Alongside it: `install.py` on a Python older
than 3.11 says so plainly instead of a traceback; a first `install.py project` on a computer that does
not yet know the folder is refused before anything is written (no half-install); `top`, `machine` and
`project` each end with what to do next; a new project's brief no longer reports an unfinished voice
thread that is only `WIP/README.md` (the start files say the same; existing folders get the wording
with `install.py top --replace-start`); and `ck` called by its full path from inside another project
answers for its own project.

**The home page says plainly what this is, and leads with the work it is for.** Collab Kit is not an
app: a person talks to Claude in the Claude app, in its built-in voice mode, and the kit is the files
and scripts behind that conversation. The README now opens with that, then the reason voice mode
needs it (a voice session runs as a cloud service that can see nothing on the phone or computer),
then context, explained plainly. The session it shows is a doctoral student working through a chapter
of her dissertation, in place of a light exchange about a garden planner; the same example runs
through `docs/how-it-works.md` and `docs/folder-structure.md`. VISION.md is rewritten as a
vision: an aim and its ideals, with what is built left to the README. It puts collaboration first
and says what that covers, from the AI as an assistant to the work to the AI bringing most of the
substance, with the person as the filter throughout; it says the voice is the assistant's own; and
it brings work between conversations into scope, with one rule: what is not in the agenda or the
knowledge does not exist for the next conversation.

**The repository is on GitHub, and its CI runs green on every system.** `github.com/sirfifer/collab-kit`
is public from 2026-11-23; until then it had never been pushed, so the CI matrix had never run. Its
first run found what only other systems show: Windows checked text out with CRLF line endings (a new
`.gitattributes` keeps every text file LF), the lease test asked Windows for a check it does not have
(skipped there, as the engine already skips it), a test wrote CRLF where Drive holds LF, and the
"gh is not installed" test could not hide a runner's own `gh`. One was a real fault: in the
project list, a new project's place named its local path and machine before its GitHub address, so a
long path or machine name cut the address off. It now comes first, as the status line already had it.

**The README is the project's home page.** About three quarters of its old length, in the order a
newcomer needs: what it is, what a session is like, what you need, how it works, where it stands,
how to try it. It says who it is for, what it needs (a Claude plan whose voice mode can use
connectors, Google Drive, a computer once), and that the project is independent of Anthropic.
Four pictures drawn to be read on a phone: the loop (`docs/images/the-loop.svg`), why a big project
fits in a voice talk (`only-what-the-talk-needs.svg`), the steps from a folder upward
(`start-with-a-folder.svg`), and one day round the loop (`one-day-round-the-loop.svg`, in
`docs/how-it-works.md`). Setting up past the folder, what an agent in a project sees, platforms and
the test commands moved to a page of their own, `docs/setup.md`. New: `CONTRIBUTING.md` and
`CODE_OF_CONDUCT.md`.

**The pages say what the code does.** A check of every claim on the public pages against the code:
the document index is an extra for a project that lives in a repository with the knowledge build and
a back end on a machine, and every project gets small named files; an agent's brief shows what is
waiting, due and in progress, not what was decided; a return can be undone while nothing has changed
its files since. `docs/for-agents.md` had `returns_in_git` the wrong way round and told agents they
could give `install.py top` an rclone remote: it now refuses one instead of creating a local folder
of that name.

**An icon for the kit's pushes.** `docs/images/collab-kit-icon.svg`, with a 1024 by 1024 and a
72 by 72 PNG: a first version, for a Pushover application of the kit's own, so its pushes are told
from everything else on a phone at a glance. `docs/notifications.md` says how.

**From a brainstorm to a project with a repository** (agenda W-035, W-037, decided in W-038;
DESIGN-0.5 section 25). Starting something new is now possible from a phone in one return. Both parts
are additive: older returns and a back end with nothing set behave as before.

- **One step.** `new-project` may carry the idea itself, so no agenda item has to exist first:
  `new-project name=<name> "<the idea, as a short title>" about="..." spoken="..."`, with what the
  talk worked out in a fenced block under it. That text becomes the project's first agenda item,
  and the top level's status says the project started. `from=W-NNN` works exactly as before. The
  start file's "Starting a project" is one step, and covers a talk that began with no project:
  say "make this a project" or "save this to Collab Kit" and the whole brainstorm goes into one
  return. The line for the Claude app's preferences (README, quick start) now names those phrases.
- **A repository, when the machine is set to.** Off unless a back end's `backend.toml` has
  `[new_projects]`. With `repositories = "~/dev"`, a project started by a return also gets a git
  repository at `<repositories>/<name>`: the kit installed, a README, a first commit. With
  `github_owner = "you"` as well, `<owner>/<name>` is created on GitHub, **always private**, and the
  first commit is pushed (needs the `gh` command, signed in; reviewed in
  [docs/gh-intake.md](docs/gh-intake.md)). The catalog then says where the project lives. A failure
  leaves the folder project ready and nothing half-made: it is said on the front page, raised as
  one critical item, and tried again on every full pass until it works, the project is undone, or
  you drop that item. At most `per_day` (3) repositories a
  day; the back end's `deny` list covers the name and the description. Only a checked project name
  and the configured owner ever reach a command line. The kit never creates a public repository
  and never changes one's visibility. `ck doctor` on the back end's machine checks that it is
  ready. Tested against a stand-in for GitHub (`tests/fake_gh.py`), not yet against a real account.
- **Fixed: undoing a `new-project` return.** Since 0.5.0 the undo failed while it ran and then
  stayed in the inbox, failing on every pass. It now takes the project's folder back.
- **Fixed: a file in `_returns/applied/` that is not a ledger** stopped every later `new-project`
  return from being applied. It is now skipped.
- **Fixed: a return written indented.** A return whose every line was indented (copied out of a
  list) was read as a return with no changes and filed away as done. It is now read as the return
  it is.
- A back end says in its heartbeat that it takes the one-step form (`"accepts"` lists
  `new-project-idea`). One that is a release behind refuses it clearly ("'new-project' needs
  from="): the return goes to `_returns/failed/` with a critical item, and nothing is made.

**To take this up:** the back end's machine pulls the kit **first**; then the folder's start file is
replaced (`install.py top "<folder>" --human "<name>" --replace-start`), since it now tells
conversations to write the one-step form; then each project is upgraded as usual. The person adds
the two phrases to the line in the Claude app's preferences. The repository setting is a separate,
later choice: add `[new_projects]` to `backend.toml` on the back end's machine and run `ck doctor`
there.

**The round trip can be heard** (agenda W-030, W-031, W-032; DESIGN-0.5 section 24). A day's
walk-through by voice found the loop working and silent in three places. All three are additive:
older returns, items, and back ends keep working.

- **What finished is said.** The agenda's front page gains "What happened in the last two days":
  status lines from every project, items settled or dropped, and returns still waiting in an
  inbox, at most six lines of each. The start files tell a conversation to read the page again
  each time the talk moves to another project, or when asked, and to say what is new on it. Opt-in, `status = true`
  under `[notify]`: one push for each new status line, under the same limits as critical items.
  Every push now carries `COLLAB_KIT_KIND` (`critical`, `blocked`, or `status`), so a phone can
  give each its own priority and sound ([docs/notifications.md](docs/notifications.md) has a
  Pushover example); a command that ignores it works as before.
- **A blocked agent's question reaches the person, and the answer reaches the agent.** The Collab
  Kit section agents read, and both skills, now say: when the work cannot go on, file the question
  as critical. `ck ask "..." --blocks W-012` does that and names the item that waits (a new,
  optional `blocks=` on `new-item` and `set`; the front page, `ck show`, `ck items` and the brief
  show the link). Settling the question also logs the answer on the item that waited.
  `ck wait W-015` (or `ck wait <the id ck ask printed>`) waits until the question is settled (exit
  0), dropped (3), or the time is up (4), and prints the answer as data, never as an instruction.
  A session that has ended is not resumed: its successor's brief shows the answer.
  A back end now says in its heartbeat which additions it accepts; until yours is updated,
  `ck ask --blocks` writes the link as text in the question, so nothing is refused.
- **A back end that is down can be heard.** The front page's health is a time (the last full pass),
  not a date. The minute check writes the time of every check to a small file,
  `agenda/00-HEARTBEAT.md` (one write a minute; the page itself is not rewritten). The start files
  tell a conversation to say first that the back end is down, and that new items have no numbers
  yet, when that time is more than about ten minutes old or has not moved between two readings (a
  conversation may not know the time of day: a phone test, agenda W-036); and to say so when a
  return is still waiting ten minutes on. The session
  brief and `ck doctor` report a stale heartbeat. Opt-in, `[heartbeat]` in `backend.toml`: a
  dead-man ping after each successful check, so a service outside the machine can alert the phone
  when the checks stop ([docs/notifications.md](docs/notifications.md)). `install.py top --setup
  none` retires the heartbeat file with the back end.

**To take this up:** each back end pulls the kit (`git pull`, then `ck doctor` in a project); the
schedule did not change. The folder's start files change: `install.py top "<folder>" --human
"<name>" --replace-start` (the old ones are kept). Each project's install is refreshed as usual
(skill `collab-kit-upgrade`).

**The capability walk-through is the kit's end-to-end test.**
[docs/capability-walkthrough.md](docs/capability-walkthrough.md) defines it: one invented user (a
researcher working hands-free from a phone for a whole day), her day in ten steps, twenty-one
capabilities with what each needs (the folder, a back end, or a machine with agents), four
verdicts, and the results of its runs (2026-11-22, first run: about 40% hands-free, 25% only by
typing, 35% not possible; second run, with the round-trip changes: 13 of 21 hands-free, 1 by typing,
7 not possible). A skill in this repository, `capability-walkthrough`, runs it the same way each
time and records regressions first. VISION.md gains a principle, "Simple first, and the base is
for everyone": the folder and a conversation work for everyone with nothing configured, and
everything heavier is turned on by the person who needs it. The agent guide (CLAUDE.md, AGENTS.md)
carries both as rules 9 and 10. No behaviour changed.

**The documentation explains the project to someone new** (agenda W-022). The README now opens with
what Collab Kit is for (long, fully informed working sessions about a complex project, hands-free, by
voice), what a session is like, and why voice mode cannot do that alone, and says plainly what works
today and what does not yet. Two new pages: [docs/how-it-works.md](docs/how-it-works.md) follows one
session round the whole loop (what is loaded when, one return's life, how fast, why the back end has
no AI), with a diagram of the flow (`docs/images/how-collab-kit-works.svg`);
[docs/folder-structure.md](docs/folder-structure.md) shows every folder and file, who writes and
reads each, and the ten rules the layout follows. VISION.md gains "What it makes possible". No
behaviour changed.

**A full pass over rclone takes seconds, not 20 minutes** (agenda W-020). A back end reaching the
folder through rclone read every file with its own `rclone cat`, 4 to 16 seconds each, and the front
page alone reads every agenda item: a pass took 20 to 30 minutes, and every arriving return started
one. A pass now lists the whole folder once (`lsjson -R` with md5s) and downloads a file only when
its md5 is not in the back end's cache (`<work>/rclone-cache/`); every other listing and read comes
from the listing and the cache, and writes go through rclone as before and update both. Before
writing what it decided from the listing, a pass looks again: a return reads each file it changes as
it is now (and plans again if one moved on), a return changed since the listing settles again, and the
mirror lists its project's copy again. The lease is always read as it is now, checked once before the
first project and renewed every two minutes; the mirror's state file is written only when it changed. A name Drive holds twice still fails closed, and a Google-native file is still
never read. Every pass ends with one log line: how long it took and its rclone calls. Sessions on a
machine that reaches the folder through rclone read it the same way (the cache in the machine's
state folder), so a brief there takes seconds rather than minutes, inside the session hook's 30.
Through a synced folder nothing changed. See DESIGN-0.5 section 22.

**A back end writes nothing to a folder that is not a Collab Kit folder.** Before taking its lease,
a pass looks at the folder's top; without `00-START-HERE.md` or `agenda/` it refuses to run, names
the folder, and writes nothing. Found on the Studio on 2026-11-20: answering Yes to rclone's "Shared
Drive" question on a reconnect empties `root_folder_id`, which points the remote at another drive.
The docs now say to answer No, and to check the remote with `rclone lsf <remote>: --max-depth 1`
after any reconnect.

## 0.5.3 (2026-11-19)

The kit dogfooded on itself, and checked the way an agent meets it: an AI agent with no context
installed, used, upgraded, broke and repaired Collab Kit in a sandbox from the documentation alone,
and an audit compared every design statement with the code. What they found is fixed here.

**For agents: one procedure.** [docs/for-agents.md](docs/for-agents.md) is the step-by-step for
installing, upgrading, checking and repairing Collab Kit, linked from the README's first lines. The
kit's own repository now has a `CLAUDE.md` and `AGENTS.md` for agents working on the kit itself.

**The kit runs on itself.** Collab Kit is installed in its own repository (`tools/collab-kit/`, the
hooks, the skills, the Collab Kit section), and `tests/test_own_install.py` fails whenever that
install falls behind the engine.

**Installing a project creates its folder.** `install.py project` used to stop at the repository: a
project whose home is the Collab Kit folder had no folder there, so its returns waited in the
repository and nobody delivered them. It now creates the project's folder (new files only), and files
a return that marks the project live in `knowledge/projects.md`, adding its row from `--about` and
`--spoken` when it is not listed. The `project` change can add a missing row when it says what the
project is (`about=`; a misheard name without it adds nothing), and takes `where=`.

**A late back end keeps its inbox.** Once a back end has run for a folder, sessions never apply
returns themselves, even when it is late or stopped: they file, the returns wait for the back end and
its lease, and the brief and `ck doctor` say to tell the person. Before, a session applied them
itself, without the lease, and overwrote the front page's warning that the back end had stopped.
`install.py top --setup none` (retiring a back end) now retires its heartbeat, so sessions apply
again.

**Upgrades in one command per place.** `install.py top --replace-start` also brings the start file of
each project homed in the folder current (keeping its `Project:` line), and `install.py project
--replace-start` does the same for one project. Old versions are kept.

**Tools that say what to do.**
- `ck doctor` prints where the kit's checkout is, lists each failure with the command that fixes it,
  and exits 1 when anything needs fixing.
- `ck apply` with no folder applies this project's own waiting returns (level 1 only). With a folder,
  it refuses one that is not a unit, and refuses when no waiting return names the given unit, where
  it used to set every return aside as a stray.
- A damaged engine in a project prints the command that repairs it instead of a traceback; in a hook,
  the agent sees it.
- `install.py backend --config-only` writes `backend.toml` and stops, for review; the dry run shows the
  config it would write. On Windows, and for systemd's lingering, it says plainly that the person
  runs the printed commands.
- `install.py machine` says when the config's kit source is older than the kit being run.
- The back end's dry run says which returns are still settling (they wait 120 seconds).
- The brief says the back end checks the inboxes every minute; it used to say "every 60 minutes".

**Fixed before release** (an independent review of the changes above):
- The tests read this machine's real Collab Kit config, and the public example's generator could
  reach the live folder. Every test module now imports `tests/isolation.py` first, which points the
  kit at a machine config that does not exist and a throwaway state folder. (The suite also runs in
  half the time.)
- `install.py project` crashed on a quote in `--about`, and could raise on a folder error after the
  repository side was written: values are now quoted for the grammar, and any folder error is reported
  as "run this again". A name the kit refuses (capitals, `repo--task`) now installs nothing and
  suggests one, and a worktree takes its main checkout's name, so no stray folder is made in the
  Collab Kit folder. The start file is written last, so an interrupted first install is finished by
  the next run. `--dry-run --check` decides the catalog step exactly as a real run does.
- A heartbeat that cannot be read just now (an rclone timeout, a Drive placeholder) counts as a back
  end that may be running: sessions file and never apply.
- `top --replace-start` reads through the store (Drive placeholders retried), skips a file it cannot
  read instead of stopping, and retires a heartbeat before the loop. `keep_description` tolerates
  extra blank lines and keeps only the description of a start file whose shape it does not know.
- `ck apply` rebuilds the front page at level 1 and accepts the top level's names (`Collab Kit`);
  the shared-client check finds rclone's default config on Windows and with `XDG_CONFIG_HOME`; the
  repair message expands `~` and gives the right advice for the kit's own checkout.
- Then a check of those fixes found more, also fixed: curly quotes and line breaks in `--about` are
  filed the way the grammar reads them back; a catalog row older than the Collab Kit column gets the
  column; `--name` never contradicts an existing `project.toml` (rename a project there), and a unit
  that is not `projects/<name>/collab-kit` is never written to; a worktree of a bare repository or a
  submodule must be named; a subfolder of a repository keeps its own name; the top start file is read
  through the store; `ck apply`'s front-page rebuild cannot fail the apply; and the repair advice for
  the kit's own checkout never suggests discarding work.

**Fixed: a back end over rclone refused every run.** Its account check asked rclone for the signed-in
account (`config userinfo`), which rclone does not support for Google Drive, so the answer was always
empty. The check now reads who owns the folder's start file (`lsjson --metadata`) and compares that
with `account` in `backend.toml`. This is the folder's owner, not the signed-in account: a folder
shared from another account is refused, which is what the setting promises. Found on the first real
run on a second machine (2026-11-18); the test stand-in for rclone had never been asked that question.

**The back end reports rclone's shared Google client.** A Google Drive remote with no OAuth client of
its own uses rclone's shared one, which Google retires during 2026 (the back end would then stop) and
which is rate-limited across every rclone user. The back end now lists it as a problem on the front
page; [docs/rclone-intake.md](docs/rclone-intake.md) says how to give the remote its own client.
An rclone error now shows its cause (the end of rclone's message, without its notices): on the first
real back end every error was cut off after the shared-client notice.

## 0.5.2 (2026-11-16)

Richard's decisions of 2026-11-15, from his phone and voice sessions (DESIGN-0.5.md section 20).

**The agenda first, always.** Every conversation reads the start file, then the agenda (before `WIP/`
and before anything else in a project): it is the one source kept up to date. The start files now say
how a conversation works here: follow through instead of offering to look; say only what you saw;
check the inbox before filing, so nothing is filed twice; and when setup needs the person's own hands,
everything else is done first and they get one script to run. Conversations never trash anything (each
trash asks for approval on the phone and stops hands-free work): finished notes move to `WIP/_done/`,
and old versions are kept. `install.py top --replace-start` now replaces any start file that is not
this kit's template, keeping its setup line and the old file in `_versions/`.

**One catalog of every project.** `knowledge/projects.md` lists every project, in Collab Kit or not,
with where it lives, its state, and a Collab Kit column (`not set up`, `requested`, `live`); a card per
project goes in `knowledge/project-cards/`. `project <folder> collab-kit=requested` asks for an
existing project to be brought in. Fixed: a `project` change filed in the top-level inbox was always
refused.

**Returns are event driven.** The back end runs every minute and does a full pass only when a return
waits (`ck backend run --if-waiting`: one listing of every inbox) or the hourly sweep is due; on macOS,
`watch` lets a synced copy's inboxes start it the moment a file lands. Its read path is the Drive API
(rclone). Upgrade: run `install.py backend --apply` again to rewrite the schedule.

**Fixed before release** (a sceptical review of this version): the minute check counted returns a pass
leaves in place, so one stuck return cost a full pass every minute (it now looks for settled changes
since the last pass); the push example in `backend.toml` was not valid TOML and its `-d` would have let a
title name a local file to send; push bookkeeping resent or dropped items after a failure or a cap; a
`collab-kit=` change on a list without that column did nothing (now refused); the "add to an earlier
return" advice could lose changes (now: never change a filed return; file what is new and name it);
the setup line kept the kit's older wording on `--replace-start`; a Google Doc in an inbox was set aside
before a conversation could move it; a refused pass counted as a pass; Windows opened a console window
every minute (now `pyw`, and no window for the programs it starts); the example's filter could empty a
front-matter block or a return's header. A check of those fixes then found: the first version of the
note rule could drop a change that came after a note (now refused); a return that settled while a pass
ran waited for the hourly sweep (only what was settled when the pass began counts as seen); a
repository-homed inbox set a fresh Google Doc aside without the settle wait; a dead pass's lease on the
same machine could be taken from a same-named machine (now only once it is five minutes stale); an item
briefly unreadable was pushed again (the back end now remembers an item for a week).

**Returns: a note after the changes is fine.** Voice conversations add "Verbatim: ..." or a sentence
after the last change, before `End.`; two of Richard's returns of 2026-11-15 were refused for it. A line
that starts with a capital and could not be a change now ends the changes when it follows a blank line
or reads as a field ("Verbatim: ..."); the note stays in the return. Nothing is ever dropped quietly: a
line that could be meant as a change ("Settled W-3", "New item ...", "Mark W-3 settled") is parsed as one
and refused if it is not, and a return with a change after its note is refused.

**Optional push notifications.** The first time a critical item appears, the back end runs one
command of yours (`[notify]` in `backend.toml`; ntfy, Pushover, and Telegram examples in
docs/notifications.md). Item text reaches it in environment variables, never on a command line.

**New: the kit itself, as an example.** `examples/the-kit-itself/` is a sanitized snapshot of Collab
Kit's own project (its agenda, applied returns with ledgers, and knowledge), laid out as
`install.py project --home repo` lays out a repository. `tests/public_example.py refresh` takes a new
snapshot (generic rules for accounts, paths, and Drive ids; the owner's private never-publish words
from a file outside the repository); `check` fails, in the tests and before every release, when the
example is not what this kit generates or reads.

**Fixed: files another device wrote could not be read in a Claude Code session.** In a synced
folder, a file written elsewhere (by a phone conversation, say) is a cloud-only placeholder until read,
and processes started under Claude Code inherit a macOS policy that forbids that download: every read
failed at once with "Resource deadlock avoided". The folder store now allows the download for its
process and reads again.

**Returns: a kind word starts a new item.** `task "Order the drip line" importance=2 "What's needed"`
means `new-item kind=task`; so do `question`, `decision`, `work-out`, and `hole`. A second quoted text on
a new item is its What's needed. Voice conversations write these unprompted.
The example leaves out whole topics (`leave_out` in its snapshot.toml): the article stays out of it.

## 0.5.1 (2026-11-15)

**Start files stay put; what is going on is on the agenda** (DESIGN-0.5.md section 19). A start file
is the one consistent way in and changes only at setup. It now says how every conversation starts
(the start file, `WIP/`, the agenda's front page, and `knowledge/projects.md` when a project comes
up) and holds no state: no health or due-soon blocks, no projects table. `agenda/00-PRESSING.md`
opens with the back end's health ("up to date as of", what it could not handle), then deadlines,
critical items, work in progress, and important items. Importance 1 means critical, raised first
everywhere; the back end files its own failures at importance 1. The Claude Code brief and
`ck items` use the same order, and the brief says plainly when a back end has stopped.
The front page exists at every level: without a back end, Claude Code sessions rebuild it and
conversations keep it current. The back end sets the start file's setup line once, on its first run,
and leaves a hand-edited line alone; `install.py top --replace-start` replaces a start file from
before 0.5.1 (the old one is kept), and `--setup` sets the line by hand. Projects are listed only in
`knowledge/projects.md`. Start files name the kit's series (0.5), so a patch release never changes
them. A review of this change found that a forged ledger could still reach across units through
`undo`: a project's ledger now reaches the top level only for its own row in the projects list.

## 0.5.0 (2026-11-15)

The release that makes Collab Kit work from a phone for weeks without touching the back end
(VISION.md), and makes it a native part of every project an AI agent works in. The design record is
DESIGN-0.5.md.

**New: the layout.** One Collab Kit folder: a top level (`00-START-HERE.md`, `_returns/`, `agenda/`,
`knowledge/`, `WIP/`) and `projects/<name>/collab-kit/` shaped the same way. A project's home is
either that folder or its repository (`collab-kit/` in the repository).

**New: returns with a grammar.** Every change to an agenda or knowledge is a return with a
`Changes v1:` block (`new-item`, `set`, `log`, `settle`, `snooze`, `withdraw`, `reopen`, `status`,
`knowledge`, `project`, `new-project`, `push-request`, `undo`), applied whole or not at all, at most
once, with a ledger. Conversations apply their own returns when no back end runs (level 1);
otherwise the back end does.

**New: the back end is scripts only.** `ck backend run`: a lease (one runner at a time), every inbox
applied, repository-homed projects pulled, applied, committed (`collab-kit/` only), pushed under
guards (private repositories only unless allowed, a deny-list), and mirrored to the cloud folder
(copy, never sync; an edit to a mirror is saved as a return first). It writes the top-level start
file's setup line once, and `agenda/00-PRESSING.md` across every project (0.5.1: with its health). Scheduled by
launchd (through `collab-kit-runner` when the folder is a Drive for desktop folder), a systemd user
timer, or Task Scheduler: `install.py backend`.

**New: native in every project.** `install.py project <repo>` installs, into the repository:
`tools/collab-kit/` (the engine and the `ck` command), a Collab Kit section in `CLAUDE.md` and
`AGENTS.md`, hooks in `.claude/settings.json` (a session-start brief: the inbox, what is in progress
and due, recent status, other unmerged work, a kit-update notice; and a check that asks the agent to
record its work in Collab Kit when it changed files and recorded nothing), and the `collab-kit`,
`collab-kit-return`, and `collab-kit-upgrade` skills. `install.py machine --user-hooks` adds
user-level hooks so sessions started in a parent folder are briefed the first time they touch a
project. Verified with the real Claude Code (`tests/live-native-layer.sh`).

**New: starting a project by voice** (`new-project`, from an idea on the top-level agenda), moving
items between projects, approved pushes as agenda tasks, versioning by name with retention and
pinning (in the start file), WIP checkpoint notes, the seven-call reply cap.

**Changed.** The 0.4 AI curator leaves the base product. The 0.4 knowledge build (`kb.py`) stays for
projects that split their documents into sections; with `[knowledge].agenda = false` it leaves the
agenda to 0.5.

**Moving from 0.4.** `install.py migrate-04 <repo>` (channels to `collab-kit/`, agenda items
converted: importance runs the other way and `done` becomes `settled`), then
`install.py project <repo> --home repo`. Unload the 0.4 scheduled jobs first.

**Security and integrity.** Text from outside is fenced wherever an agent reads it; the back end
validates every path a return or a ledger names (a forged-ledger traversal was found and fixed in
review before release); every unpushed commit is checked against the deny-list and its paths before
a push; a failed push loses nothing. See SECURITY.md, "Text from outside", and DESIGN-0.5.md section
18.

## 0.4.0 (2026-11-11)

The parent folder, the fenced curator pass, captures in git as a forced choice, the launchd runner
for Google Drive access. See DESIGN.md.
