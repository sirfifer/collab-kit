# The capability walk-through: Collab Kit's end-to-end test

The unit tests check that the engine does what its code says. This test checks something else:
**can a person get the work done?** An agent lives through one demanding day as an invented user,
step by step, and says for each thing she tries whether the system lets her do it, what gets in the
way, and what is missing.

It is the kit's regression test for capabilities. A capability is not a function that returns the
right value: it is a piece of work a person can finish, such as "hear that the experiment ended" or
"turn an idea into a project with a repository". Run it the same way each time, compare with the
last run, and the kit can never quietly lose something a person relied on.

An agent runs it with the skill `capability-walkthrough`
(`.claude/skills/capability-walkthrough/SKILL.md`). This page is the test itself: the user, her
day, the capabilities, how each is judged, and the result of the last run.

## The user

A researcher on world-model designs for AI. She has three projects in Collab Kit:

- a research framework: long documents, split into indexed sections;
- an experiments repository: runs that take from minutes to an hour;
- a public site with explainer videos, made by a rendering pipeline.

She spends a whole day walking through Paris with her phone in a pocket: six to eight hours of
real work, by voice, touching the screen only to look at something. An always-on machine at home
runs her back end and holds her repositories.

She is invented so that the test can be hard on purpose. Every part of her day is something the
kit's owner does or wants to do.

## Her day

1. **Morning.** She asks what is pressing, then has a long talk about one theory, drawing on her
   own sections.
2. **She rewrites two sections** of the framework by talking, and wants to hear the result.
3. **She starts work:** "run the ablation", "make an explainer video of this". Ten minutes later she
   asks what happened to each, and expects a true answer: not started, running, ended and checked,
   or failed. One of them is work that belongs to no project.
4. **The metro.** The call drops, then there is no signal at all for ten minutes.
5. **Midday.** She wants to know whether the ablation finished, to see its plot, and to watch the
   video.
6. **An agent is stuck:** the render needs to know which narration to use. She answers by voice.
7. **A park bench.** She starts thinking aloud about something that belongs to no project, in a
   talk that never opened the folder. Half an hour later she says: make this a project. She expects
   a folder, a private repository, and the kit in it, so that an agent session opened there is
   briefed, without saying any of it twice.
8. **The back end is down for two hours** in the afternoon. She keeps working.
9. **Seven hours in,** the conversation is long and slow. She starts a fresh one and expects it to
   know where she was.
10. **Evening.** "Is everything saved? What is still running? Stop the render." Then she approves
    a merge and a push of the day's work.

## The capabilities

Each step of the day tests one or more of these. **Needs** says what a person must have turned on
for it: the *folder* alone (everyone has this), a *back end*, or a machine with *agents* and the
person's repositories. The base must work for everyone; the heavier capabilities are for those who
turn them on, and the test reports each level on its own.

| # | She can | Needs | Last run |
|---|---|---|---|
| C-01 | Hear what is pressing, across every project, without asking twice | folder | works |
| C-02 | Talk in depth from a project's own knowledge, down to one section | folder | works |
| C-03 | Think aloud and have it saved as she goes | folder | works |
| C-04 | Switch between projects in one conversation | folder | works |
| C-05 | Lose the call and lose almost nothing | folder | works |
| C-06 | Keep capturing with no signal at all | folder | no |
| C-07 | Change a document by voice and hear the new text | agents | no: W-015 |
| C-08 | Start agent work (an experiment, a render, an edit) | agents | not yet walked since the dispatcher was built (2026-11-23, DESIGN-0.5 section 27); before: typing, W-026 |
| C-09 | Hear a text result when she asks | back end | works |
| C-10 | Learn that work finished without asking | back end | works at the start of a talk and at each change of project, or by a push she turns on; not in the middle of a talk: W-030 |
| C-11 | See a plot, a page, or a video on the phone | agents | no: W-029 |
| C-12 | Be told an agent is stuck, and have her answer reach it | back end | works for a session that is still waiting; one that ended finds the answer in its successor's brief: W-031 |
| C-13 | Start a brainstorm that belongs to no project, with no ceremony | folder | works; a talk that never opened the folder joins in at "make this a project", if her preference line names the phrase (a phone test). Nothing is saved before that moment |
| C-14 | Turn an idea into a project by saying so | back end | works, in one return that carries the whole brainstorm; two spoken replies at about seven calls each, and she asks again to hear it is ready: W-037 |
| C-15 | Get a repository for the new project, with the kit in it, so that a session opened there is briefed (starting the agent's work is C-08) | agents | works where the back end's machine has the repository setting on (off by default: then no). The GitHub part ran only against a stand-in: unknown until a real account, W-035 |
| C-16 | Know within minutes that the back end is down | back end | works by a dead-man ping she turns on; by voice it needs a clock or a second look: unknown, W-032 and W-036 |
| C-17 | Hand a long conversation over to a fresh one | folder | no: W-033 |
| C-18 | Ask "is everything saved" and get a short, true answer | folder | works, slow: W-034 |
| C-19 | Stop or pause running work by voice | agents | no: W-026 |
| C-20 | Approve a merge and a push by voice, and have them happen | agents | no: W-015 |
| C-21 | Tell at a glance which push on the phone needs her now | back end | works with a command that picks by kind; how it looks on a lock screen is a phone test |
| C-22 | Send work and never be told it is done when it is not: the agenda says received, started, ended and checked, or failed, and what was checked | back end | not yet walked (added 2026-11-23) |
| C-23 | Be told, without asking, that work she sent was never started or failed | back end | not yet walked (added 2026-11-23) |
| C-24 | Send work that belongs to no project and have it done somewhere | agents | not yet walked (added 2026-11-23) |
| C-25 | Start a project from nothing: "create a new project", then only a name and what it is about, and no question about the setup | back end | not yet walked (added 2026-11-23, DESIGN-0.5 section 29) |
| C-26 | Ask by voice for a task to be done, the way she always has (with or without the word "send"), and have it become work an agent starts, never only an item | back end | not yet walked (added 2026-11-26) |
| C-27 | Ask about any project and hear its vision, story and state from its card; be told when a project has none | folder | not yet walked (added 2026-11-26) |
| C-28 | Ask where a project stands weeks later and hear what changed since, from a card the back end kept current without being asked | back end and dispatcher | not yet walked (added 2026-11-26) |
| C-29 | Say something about one project while talking at the top level (or about the kit itself) and have it land in that project, not at the top level; hear it when an item is in the wrong place | folder | not yet walked (added 2026-11-29, DESIGN-0.5 section 32) |
| C-30 | Start talking about work on a project that has no folder and be asked first: set it up, or is something wrong? Nothing about it is filed at the top level meanwhile | folder | not yet walked (added 2026-11-29, DESIGN-0.5 section 32) |
| C-31 | Ask "what is not pushed?" and hear, by project and machine, the work that is on one machine only; be asked "push, merge, or drop?" about work that stayed that way for a day, and have her answer recorded where the next agent on that machine finds it; hear it as one line among the critical things (how many projects), not one line per project, and get one push for all of it; never be told a push happened because she said yes | back end | not yet walked (added 2026-11-29, DESIGN-0.5 section 33; the one line added 2026-12-03, W-081) |

"W-" numbers are items on the kit's own agenda.

C-15 was worded "get a repository and a working agent" until the third run. It was reworded, not
lowered in secret: at that run nothing in the kit started an agent's work, which is C-08 and was
then `typing`. A dispatcher has been built since (DESIGN-0.5 section 27), and C-08 has not been
walked again. What C-15 judges is what a new project needs before any agent can work on it.

## How each capability is judged

One of four verdicts, each with its evidence:

| Verdict | Meaning |
|---|---|
| **works** | She can do it hands-free today. |
| **typing** | She can do it only by taking the phone out and typing, or by going to a machine. |
| **no** | She cannot do it from the phone at all. |
| **unknown** | Only a real phone can say. It goes on the list of phone tests, not in the score. |

Rules for the judge:

- **Evidence or it did not happen.** Every verdict names what makes it true: the line of a start
  file a conversation would follow, the function in the engine, the entry in the design record.
  "The docs say so" is not evidence; the code and the templates are.
- **Built, not proposed.** A capability that exists only as a proposal is `no` or `typing`, with
  the proposal named.
- **Count the cost.** Note the tool calls and the waiting each step takes. A step that needs more
  calls than one voice reply allows, or a wait nobody tells her about, is a finding even when the
  step works.
- **The docs are under test too.** Where the README, the diagrams, or the start files promise
  more than the code does, say where. Overstated documents are a failure of this test.
- **Simple first.** When something is missing, the smallest change that would give her the
  capability is the one to propose. A capability that only some people need is proposed as
  something to turn on, never as a new requirement of the base.

## What a run produces

1. **The verdict table** above, filled in again, with what changed since the last run first: any
   capability that went from `works` to something worse is a regression and is reported before
   anything else.
2. **The score:** the share of the day that works hands-free, works only by typing, and does not
   work, overall and for each level (folder, back end, agents).
3. **The gaps, worst first,** each with its evidence. A new gap becomes an agenda item; a known one
   gets a log line on its item. Nothing is left only in the report.
4. **A knowledge note** in the project's Collab Kit folder, so a voice conversation can talk about
   the result, and a status line.
5. **This page, updated:** the "Last run" column and the history below, committed.

A run changes nothing else. It reads the repository and, for the health of the round trip, the
back end's own report (`ck doctor`); it never writes to the Collab Kit folder except through `ck`.

## When to run it

- Before every release.
- After any change to what a conversation is told to do (the start-file templates), to the grammar,
  or to what the back end does with a return.
- When the owner asks, or when a new kind of work shows up that the day does not cover yet.

## Growing the test

The day is meant to grow. When a new need appears (a new kind of work, a new way of starting or
finishing it), add a step to the day and a capability to the table in the same change, marked
"not yet walked" until the next run. Capabilities are never removed: one that no longer matters is
marked retired, with the reason, so the history stays readable.

## History

| Run | Hands-free | Typing only | Neither | Notes |
|---|---|---|---|---|
| 2026-11-22 (kit 0.5.3) | about 40% | about 25% | about 35% | The first run. Ten gaps; nine filed as agenda items W-026 and W-029 to W-035, with W-015. C-13 and C-21 were added afterwards and are not yet walked. Its shares were of the day; counted by capability its table gives 8 works, 1 typing, 10 no, of 19. |
| 2026-11-22, third run (kit 0.5.3 with section 24 and the new-project work, DESIGN-0.5 section 25) | 14 of 21 (67%) with the repository setting on; 13 of 21 (62%) with nothing set | 1 of 21 (5%) | 6 of 21 (29%); 7 with nothing set | No regression. C-14 changed from two steps to one return; C-15 from no to works where the setting is on, its GitHub part unknown until a real account (held out as unknown, the count is 13 works, 1 typing, 6 no, 1 unknown). By level: folder 7 of 9, back end 6 of 6, agents 1 of 6 with the setting on (1 typing). The run found, in the work under test, that a return copied with the indentation of the start file's example was filed as done with no changes: fixed before the commit, with the step's cost (two calls fewer) and three sentences that said more than the code. Judged from the repository: the owner's back end and start files did not yet run this version. |
| 2026-11-22, second run (kit 0.5.3 with the round-trip fixes, DESIGN-0.5 section 24) | 13 of 21 (62%) | 1 of 21 (5%) | 7 of 21 (33%) | Counted by capability ("slow" counts as works). No regression. C-10, C-12 and C-16 changed from no to works, each with a limit named in the table; C-13 and C-21 walked for the first time. By level: folder 7 of 9, back end 6 of 6 (three of them through settings that are off until turned on), agents 0 of 6 (1 typing). The way in now costs about seven calls with a back end, the limit of one spoken reply. Judged from the repository: the owner's back end and start files did not yet run this version. |
