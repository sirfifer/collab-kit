# The install walk-through

The capability walk-through ([capability-walkthrough.md](capability-walkthrough.md)) asks whether a
person can get their work done once Collab Kit is set up. This one asks the question before it: can a
person who has never seen the kit set it up, and does what they end up with work the way the pages
promised? It has two halves.

1. **The scripted walk** (`tests/install_walkthrough.py`). Three newcomers install the kit for real:
   the commands they would type run as programs, in a home folder of their own inside a temporary
   directory, and every result they are promised is checked. Only the outside world is simulated.
   It runs with the unit tests, so CI runs it on Windows, macOS and Linux on every push.
2. **The reading walk** (skill `install-walkthrough`). Fresh AI agents, each told only "set this up
   for me" and pointed at the README, try each newcomer's path in a sandbox and report every place the
   pages left them guessing. A script cannot tell whether a page is clear; an agent that has never
   seen the kit can. It costs a little and runs before a release, and after any change to how the kit
   is installed or to the pages that say how.

## The three newcomers

| Who | What they want | What they run | What must be true at the end |
|---|---|---|---|
| **Maya**, phone first, not a developer | to talk to her projects by voice | `install.py setup` once, on a computer; then only the phone | a Collab Kit folder in her Google Drive, written for her, with every file the start file tells a conversation to open; the exact line to paste into the Claude app and the account to use; nothing written anywhere else; running it again changes nothing |
| **Priya**, a developer with Claude Code | voice on the walk, and her Claude Code sessions taking part | `install.py setup --repo <repo>` | the project's folder in Drive and its row in the catalog; only the kit's files in her repository; `ck doctor` passes; a session opens with the brief; an agent's question lands on her agenda; an answer she gave from the phone is applied |
| **Richard**, the full setup | everything filed within minutes, by a machine that stays on | `setup` on a laptop; `machine`, `backend --config-only` and the back end's minute check on an always-on machine that reaches Drive through rclone | the schedule is only shown until `--apply`; one pass files the phone's return and puts a critical item on the front page; the start file now says a back end runs; the heartbeat exists; the laptop's sessions file and stop, and the next pass applies what they filed |

## What is real and what is simulated

| Real | Simulated |
|---|---|
| `install.py` (every command a person types) | **Google Drive for desktop**: a folder at `~/Library/CloudStorage/GoogleDrive-<account>/My Drive` in the person's own home, where the real one appears on a Mac |
| the installed `tools/collab-kit/ck` in the repository, and the session-start hook as Claude Code calls it | **the phone**: a return written straight into an inbox, as the Claude app's Drive connector writes one, dated three minutes back so it counts as settled |
| git, the files written, the back end's pass (`ck backend run --if-waiting`, the schedule's own command) | **rclone**: `tests/fake_rclone.py`, which maps a remote onto a folder with rclone's output shapes |
| a home folder per person and per machine, so nothing reads this computer's own setup | **the schedule**: never loaded (`--apply` is not run); the pass is run by hand, as the schedule would |

What it cannot show: whether the real Claude app finds and follows the start file, the screens of the
Claude app, Google's sign-in and OAuth steps, a real schedule firing, and Drive's own sync. Those are
on the phone tests (agenda W-036) and on the reading walk's list of what only a person can check.

## Running it

```bash
python3 tests/install_walkthrough.py          # a report per person; exit 1 if any check fails
python3 tests/install_walkthrough.py --keep   # the same, and leave the sandbox to look at
```

A check that fails names what it expected and shows the end of what the command printed.

**When the install changes, the walk changes with it.** A new step in setting up (a new command, a
new file a conversation is told to open, a new shape for the agenda) adds a check to the person it
affects in the same commit, so the walk always describes what a newcomer goes through today.

## History

| Date | Kit | Scripted walk | Reading walk | Notes |
|---|---|---|---|---|
| 2026-11-22 | 0.5.3 | (by hand, before the script) | three people, by hand; one agent | the first walk: the old Python traceback, the half-install, the false unfinished thread, no "next" after a command; the findings are in the project's knowledge, `install-experience-2026-11-22.md` |
| 2026-11-23 | 0.5.3 | 43 of 43 | not run | the script written; run against the kit before 2026-11-23 it fails at every person's first step |
