---
name: install-walkthrough
description: Run Collab Kit's install QA - three invented newcomers (phone only, a developer with Claude Code, the full back end setup) install the kit for real in a sandbox with Google Drive and rclone simulated, every promised result is checked, and fresh agents read the pages as a newcomer would and report where they had to guess. Use before a release, after any change to install.py, the installer, the start files, the agenda's shape, or the pages that say how to set up, and when asked to "run the install test", "test the install", "run the install walk-through", "QA the install", or "would a new user get this working".
---

# Run the install walk-through

The test is defined in [docs/install-walkthrough.md](../../../docs/install-walkthrough.md): the three
people, what is real and what is simulated, and the history. Read it first. This file is only the
procedure. It belongs to the kit's own repository and is written by hand (the installer does not
manage it).

## 1. Before the run

```bash
git log --oneline -15            # what changed since the last run (the History table's date)
tools/collab-kit/ck items | grep -i -E "install|setup|agenda|folder"   # open items it touches
```

Note the kit version (`VERSION`) and the commit. The walk changes no code while it runs: what it
finds becomes a fix afterwards, or an agenda item.

## 2. The scripted walk

```bash
python3 tests/install_walkthrough.py
```

Every check must pass. A failure is either a regression (the install broke: find the commit, fix it
first) or the walk being out of date (the install changed on purpose and the walk was not told). In
the second case, change the walk in the same commit as the change it missed, never to make a red
check green without understanding it. Run it with `--keep` to look at the sandbox.

## 3. The reading walk

Hand each person's path to **one subagent each, with a fresh context**, in parallel, on a cheaper
model. Each gets only this:

- who they are playing, from the table in the page (Maya, Priya or Richard), and what that person
  asked for, in the person's own words;
- the instruction to start where a newcomer starts: the repository's `README.md`, then only the pages
  it points to; no engine source unless a page sends them there or something fails;
- a sandbox: a copy of the kit from `git archive HEAD` in the scratchpad, `HOME` set to a folder there
  on every command, a pretend Drive at `$HOME/Library/CloudStorage/GoogleDrive-<account>/My Drive`,
  a pretend repository; never the real `~/.claude`, `~/.config`, `~/Library`, or anything under the
  real home;
- what is forbidden: `install.py backend --apply`, `launchctl`, `systemctl`, `crontab`, a real
  rclone, the network, `git push`. Where a page tells them to do one of these, they stop and write
  what they would hand to the person;
- what to return, under 900 words: the steps taken with each command and whether it worked; every
  point of friction quoted with the page and line that caused it; the message they would end with
  to the person; how sure they are the person now has a working setup, and why.

## 4. Check what came back

A reading walk is a report, not proof. Reproduce every friction point that claims a command failed
or misbehaved before recording it; an agent can be wrong about what it saw. Keep the ones that would
stop or mislead a real newcomer; drop matters of taste.

## 5. Record the result

- In the repository (in a worktree): a row in the History table of `docs/install-walkthrough.md`;
  a fix for each install bug found, with a check added to the scripted walk so it cannot return;
  a page corrected where it misled. Run the unit tests, commit.
- Through `ck` (skill `collab-kit-return`): a `hole` item for each problem not fixed now (check
  `ck items` first so nothing is filed twice), `ck ask` for what is the owner's to decide, a
  knowledge note `install-walkthrough-YYYY-MM-DD.md` written to be read aloud, and a status line
  with the score.

## 6. Tell the owner

Regressions first, then the scripted score against the last run, then what the reading walk found,
worst first, then decisions that are theirs. Name each file as a link. Say what was not checked: the
real phone and the Claude app, Google sign-in, a real schedule, real Drive sync.
