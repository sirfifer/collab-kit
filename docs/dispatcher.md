# Setting up a dispatcher

A dispatcher starts the work you send from a conversation (a return marked `State: dispatched`, or any task the person sends), on a
machine of yours, and checks what each session left before the agenda says anything about it. It is
optional and off until you set it up. The design is in [DESIGN-0.5.md](../DESIGN-0.5.md), section 27;
every setting is described at the top of [dispatch.py](../engine/collab_kit/dispatch.py).

Without one, sent work is still received and listed on the front page, and after ten minutes the
back end says nobody started it. That is true, and it is the safe state to return to: unload the
dispatcher and nothing else changes.

<p align="center">
  <img src="images/work-sent-out.svg" width="480"
       alt="Work you send out, in five moments. You ask out loud, on a walk, for an agent to go through the Harbor Street minutes; Claude reads it back and sends it as one return. Minutes later the agenda has an item that carries all of it and says received, and nothing more. A dispatcher on your own machine, off until you set one up, starts an agent's session in a branch of its own: started. A program checks what the session left (its commits, your project's tests, the agent's own account) before the agenda says finished; otherwise it says blocked, or failed. The result comes back to you on the agenda, and on your phone if you want, and the work waits on its branch until you have judged it. If nobody started it within ten minutes, or it failed, you hear that first.">
</p>

The dispatcher is the third and fourth moments of that picture. It serves projects whose agenda
lives in the Collab Kit folder; a project whose home is its repository is not served yet. The
installer does not write its schedule: step 4 below is by hand.

## What a session may do is yours to choose

The command in `dispatch.toml` is the whole of a session's permissions. Two things were learned on
the first real machine:

- **Do not let it inherit the machine's own settings.** A machine used for unattended work often
  allows every shell command in its user settings. A session started with only
  `--permission-mode acceptEdits` inherits that: an open shell, working from text that arrived in a
  folder.
- **Edit-only cannot work.** With no shell a session cannot commit and cannot leave its account with
  `ck`, so every task ends `failed` with "no commit and no account".

- **Do not give it the project's own `ck`.** `tools/collab-kit/ck` is a file in the session's
  worktree: a session that may edit files and may run that file may run anything. A session gets
  `engine/ck-session` from the kit's own checkout instead, by its full path. It reads the agenda
  and files the session's own account, questions, status and knowledge (`log`, `status`,
  `knowledge` and `new-item` lines), for the project and item the dispatcher named. It refuses
  everything else `ck` can do, and a session cannot settle, drop or undo anything with it: those
  stay yours (found by review, 2026-12-14).
- **Turn the project's hooks off for the session.** A hook is a script in the worktree, run with
  no permission check: the session could rewrite the script its own Stop hook runs. Every session
  is told to run `ck-session brief` itself, since no hook shows it one.

The form below gives a session what the check needs and refuses the rest. An earlier form was
probed before use on the first real machine (2026-11-24): the commit, `ck brief` and the tests ran;
`git push`, `curl`, and reading or writing outside the worktree were refused. Two things have
changed since, from Claude Code's documentation and the kit's own tests, and have not been probed
on a real machine yet: `ck-session` in the place of `tools/collab-kit/ck`, and the hooks turned
off. Step 1 below is where you probe them on yours.

```toml
[dispatch]
cloud = "~/collab-kit"                 # or rclone:remote:path, with rclone and rclone_config as in backend.toml
machine = "studio"
home = "~/My Collab Kit"
max_minutes = 60
max_running = 1
max_starts_per_day = 24
command = ["/full/path/to/claude", "-p",
  "--setting-sources", "project", "--strict-mcp-config",
  "--settings", '{"disableAllHooks": true}',
  "--permission-mode", "acceptEdits", "--permission-prompts", "none",
  "--tools", "Bash,Read,Edit,Write,Glob,Grep",
  "--allowedTools", "Bash(git add:*)", "Bash(git commit:*)", "Bash(git status:*)", "Bash(git diff:*)",
  "Bash(git log:*)", "Bash(/full/path/to/collab-kit/engine/ck-session:*)",
  "Bash(/full/path/to/python3 -m unittest:*)"]
notes = "You may run only: git add, git commit, git status, git diff, git log; the ck-session command named above; and /full/path/to/python3 -m unittest ... . Python is /full/path/to/python3: plain python3 is refused."

[[project]]
name = "garden-planner"
dir = "~/dev/garden-planner"
check = ["/full/path/to/python3", "-m", "unittest", "discover", "-s", "tests"]
```

- `--setting-sources project` leaves the machine's user settings out; the project's own stay.
- `--settings '{"disableAllHooks": true}'` turns the project's hooks off for this run, whatever the
  project's settings say.
- `/full/path/to/collab-kit/engine/ck-session` is the kit's checkout the dispatcher itself runs
  from, a path with no spaces. Every session is told that path, and to use it where the project's
  instructions say `tools/collab-kit/ck`. Never allow `tools/collab-kit/ck`, or the kit's own
  `engine/ck`, for a session: `ck-session` is the only form made for one. A command that names
  either starts nothing, and the dispatcher's log says why.
- `--permission-prompts none` refuses anything that would ask: nobody is there to answer.
- `notes` is told to every session, above the task. A session cannot see the list it was given, so
  say it in words, with full paths. Without it a session tries `python3`, is refused, and stops.

### What this is not

It is a guard against accidents (a push, a download, a write somewhere else), and against text in a
task talking an agent into one. It is not a wall against whoever can write into your folder:

- **The tests are the session's own code.** A session that may run `python3 -m unittest` may edit a
  test first. The same holds for every command you allow that runs a file kept in the worktree.
- **Your `check` runs with no permissions at all.** After a session ends, the dispatcher runs the
  project's check on the session's branch, as you. It is what makes `finished` mean something, and
  it runs whatever the session committed.
- **A command allowed by its first words can do more than its name says.** `git diff` and `git log`
  take options that write a file; nothing in the kit checks a command's arguments.

So treat write access to the folder as access to this machine, and keep the folder private to you.
If the machine has to hold even against its own folder, run the session and the check inside an
operating-system sandbox or under a separate user. Claude Code has a sandbox for its shell
commands (`sandbox.enabled`, with `sandbox.allowUnsandboxedCommands` false and
`sandbox.failIfUnavailable` true), which confines writes to the worktree and the network to hosts
you list. The kit does not set it up, has not been tested with it, and it does not cover the
`check`.

## Steps

1. Run one session by hand with the exact command, in a scratch git worktree, and ask it to do one
   thing from each side of the line: commit a file and run `ck-session version` by its full path
   (must work); `git push --dry-run`, a download, a write outside the folder, `tools/collab-kit/ck
   brief`, and `ck-session dispatch run` (must be refused). Make the project's Stop hook leave a
   mark (a line appended to a file) and see that it left none. `ck-session` answers for a project
   only inside a session the dispatcher started, so step 5 is where it files something. On macOS run it the way the
   schedule will (a LaunchAgent in the `gui/` domain), since a sign-in kept in the login keychain is
   not readable over ssh.
2. Run the project's `check` by hand on a clean checkout. If it fails there, no task can end
   `finished`.
3. `ck dispatch run --dry-run` says what it would start. Anything already `received` starts the
   minute the schedule is loaded.
4. Schedule `ck dispatch run --config <dispatch.toml>` every minute, with the same environment the
   back end has. On macOS set `AbandonProcessGroup` in the LaunchAgent, so launchd leaves a session
   running when the run that started it exits.
5. Send one small piece of real work and read the result yourself: the branch, the session's log
   (its path is in the result), and the item.

## Reading a result

`finished` means: the command ended normally, there is a commit or an account, and the check passed.
The work is on a branch on that machine (`ck/W-031-...`), never merged or pushed. `blocked` names the
question it waits for; settling the question starts it again. `failed` says what was found. A result
that says "the folder had not caught up" was judged before the back end had applied what the session
filed: read the item again a few minutes later.

## Project cards

A `[cards]` table in `dispatch.toml` has the dispatcher keep the top level's project cards current
(DESIGN-0.5 section 31). It does only the card work the back end sends (with `[cards] send = true` in
`backend.toml`): top-level items titled "Refresh the project card for <folder>" or "Write the project
card for <folder>". Nothing else at the top level is started, and card work is never given to a
session.

    [cards]
    command = ["/full/path/to/claude", "-p", "--tools", "", "--strict-mcp-config",
               "--setting-sources", "project"]
    local_roots = ["~/dev", "~/projects"]   # where the projects' repositories are on this machine
    owners = ["sam-example"]                # origin's branches count when origin belongs to one of these
    max_minutes = 10

For each item it reads the card, the project's row in `knowledge/projects.md`, the commits since the
card (local branches, and origin's as last fetched when origin is one of `owners`), the project's
agenda entries since, its README for a first card, and the shape of a card. All of it goes to the
command on standard input, inside data fences; the command runs in an empty folder and prints the
card. `--tools ""` gives it no tools at all (tested 2026-11-26: asked to run a command, it can only
say it has none), so nothing a commit message or an agenda entry says can make it act.

The card that comes back is checked: it begins with its title line, keeps every section the card had,
is not much shorter, holds no data fence, and the card was not changed by anyone meanwhile. Then one
return carries the new card, `work ... state=finished` with what was checked, and the item settled
(Richard, 2026-11-26: card upkeep runs hands-free). The card it replaces is in
`knowledge/project-cards/_versions/`. A card that fails a check is not filed; the item is `failed` and
says why, and the back end raises it and pushes it. Routine card work (started, finished) is never
pushed. Tried on 2026-11-26 with a real card of about 13,000 characters: the rewrite kept every
section, changed what the one new commit had changed, and passed the checks.

To try it: `ck dispatch run --dry-run` names the card work it would start; then send one by setting
`send = true` and read the card and the item yourself.
