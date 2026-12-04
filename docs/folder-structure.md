# The folder, and the method behind it

Everything Collab Kit knows is in one folder of plain files. This page shows that folder in full, says
who writes and reads each part, and then explains the rules the layout follows and why each exists.
How the parts move is on its own page: [how it works](how-it-works.md). Section numbers in brackets
point into the design record, [DESIGN-0.5.md](../DESIGN-0.5.md).

To browse a real one instead of reading about it: [examples/the-kit-itself](../examples/the-kit-itself/README.md)
is one project of the author's own (this one), as it sits in a repository, sanitized: a snapshot of
2026-11-19, with its generated files checked by a test.

## The whole folder

```
collab-kit/                        in your cloud drive
  00-START-HERE.md                 the way in: how to work here
  agenda/
    00-PRESSING.md                 the front page (generated)
    00-HEARTBEAT.md                when the back end last checked (generated)
    W-003-which-conference.md          one file per item
  knowledge/
    projects.md                    the catalog: every project you have
    project-cards/<folder>.md      a project's vision, story, timeline
    status.md                      what work outside conversations did
    repositories.md                every name already taken (generated)
    work-not-safe/<machine>.json   what one machine holds that is not pushed (generated; optional)
  _returns/                        the top-level inbox
    2026-12-01-0915-conference.md       a return, waiting
    applied/                       applied returns, each with its ledger
    failed/                        could not be applied as written
    strays/                        files that do not belong here
  wip/
    2026-12-01-0900-conference-01.md    a checkpoint note
    _done/                         notes from finished saves
  _backend/                        the back end's own: lease, heartbeat
  projects/
    dissertation/
      collab-kit/                  one project, shaped like the top
        00-START-HERE.md
        agenda/   knowledge/   _returns/   wip/
      ...                          the project itself, if it lives here
```

Any folder may also hold `_versions/`: the earlier versions of files in it.

### The four channels

| Channel | Direction | Holds | Written by | Read by |
|---|---|---|---|---|
| `agenda/` | project to person | What needs you: questions, decisions, things to work out, holes, tasks, ideas for projects. One file per item. | scripts, from returns | every conversation, first; every agent, in its brief |
| `knowledge/` | project to conversation | What the project knows, and `status.md`: what work outside conversations has done | scripts, from returns; the knowledge build, from the project's own documents | conversations, as deep as the talk needs |
| `_returns/` | conversation and agent to project | The inbox. Every change arrives here first, as a return. | conversations, agents (`ck`) | the back end; at level 1, the conversation itself |
| `wip/` | conversation to its next self | Checkpoint notes between saves | conversations | the next conversation, if a call dropped |

### The top level, and a project

| | Top level | A project |
|---|---|---|
| About | No single project, or several | One project |
| Agenda | Items across everything; ideas growing into projects; the front page for the whole folder | The project's own items |
| Knowledge | Your world of work: every project, your setup, standards, status | What this project knows |
| Inbox | Anything about no single project; new projects (one return can carry a whole brainstorm) | Changes to this project only |
| You say | "What's on my agenda?", "I have an idea for something new" | "Let's get into the dissertation" |

A project's inbox can change only that project, and its own row in the catalog [12, 19].

**One question decides where a thing goes: is it about exactly one project?** [32]

<p align="center">
  <img src="images/where-a-thing-goes.svg" width="480"
       alt="Where a thing goes, drawn as a signpost with three arms. Something is said on a walk, and one question decides where it is filed: is it about exactly one project? Yes, and the project has a folder: to that project, always, to its inbox, its notes and its agenda, whatever kind of thing it is. Yes, but it has no folder: nowhere yet; Claude, or the agent, stops and asks you whether to set it up or whether something is wrong. No, it is about several projects or none: to the top level, which is your work as a whole, a comparison, or an idea that is not a project yet. Something filed in the wrong place anyway is listed on the agenda's front page until a talk moves it.">
</p>

| | It goes |
|---|---|
| Yes, and the project has a folder | to that project: its inbox, its `wip/`, its agenda. Always, whatever kind of thing it is, and whatever the project is: when Collab Kit itself is one of your projects, a change to how it works goes there, not to the top level |
| Yes, and the project has no folder | nowhere yet. The conversation, or the agent, stops and asks you: set it up, or is something wrong (a project the catalog calls `live` with no folder)? Its work is never put at the top level instead |
| No: several projects, or none | to the top level: your work as a whole (the catalog, the cards, standards, the setup), an idea that is not a project yet, starting a project or bringing one in |

Three things hold that rule in place. The back end refuses, in a project's inbox, an item that names
another project, and sets aside a return addressed to another unit. The front page lists, under "At
the top level, but about one project", every open top-level item that names a project with a folder,
so the next conversation moves it. And a session's brief says first when its project has no folder.
The report is all the back end does about it: a top-level return that names a project is still
applied as written, and the conversation makes the move.

Why it matters: an agent working on a project reads that project's agenda, and a dispatcher serves
the projects it lists. An item left at the top level is seen by neither, so nobody does it.

### Project cards

Every project in the catalog has a card, `knowledge/project-cards/<folder>.md`, at the top level
[30]. Its parts are fixed: the vision; what it is and how it is built; where it stands; what is in
progress and what is needed next; the story; the timeline; and a few more (the start file lists
them). A card is what lets a conversation have an informed first talk about any project, and
answer questions across all of them, without opening each one.

A card is a snapshot of something that keeps moving, so the back end watches the distance. On
every full pass it counts, for each project, the commits and the agenda entries since the card was
written, and the front page lists the cards that have fallen behind, and the projects that have no
card at all. Where you turn it on, each such card is sent out as its own piece of work and
rewritten for you; the card it replaces is kept in `project-cards/_versions/` [31].

## An agenda item

One file, `W-NNN-short-slug.md`. The number is given by the scripts when the return is applied, and is
never reused.

```
+++
id = "W-012"
title = "What should chapter three argue?"
kind = "decision"        # question | decision | work-out | hole | task | project
importance = 2           # 1 critical, 2 important, 3 normal, 4 and 5 later
status = "open"          # open | in-progress | settled | dropped
due = "2026-12-12"       # optional
project = ""
+++

## What's needed
## What we know so far
## Done when
## Log
- 2026-11-28: the committee's comment: the two explanations may not be separable (return ...)
```

Two fields carry all the priority there is. **Importance 1 means critical**: raised at the start of
every conversation until it is settled. **Urgency is the due date**: anything overdue or due within a
week is raised the same way [19].

Two more fields appear only where they apply. An item that tracks work you sent carries `work`:
`received`, `started`, `blocked`, `finished` or `failed`, set by returns as the work moves, and
never the same thing as `settled`, which stays yours [27]. A question that an agent cannot go on
without carries `blocks = "W-012"`, the item that waits for the answer [24].

## The front page

`agenda/00-PRESSING.md` is generated from every agenda in the folder. It is the second file every
conversation reads, so it is where anything urgent lives.

```
# What needs attention first, across everything

**Up to date as of 2026-12-01 09:24 UTC**: the back end's last full pass. ...

## Raise with Maya first: the back end could not handle these
## Overdue and due in the next two weeks
- **What should chapter three argue?** (dissertation W-012; due 2026-12-12; decision, importance 2)

## Critical (importance 1)
- **The archive export fails on issues before 2019** (newsletter W-005; question, importance 1)

## Work sent to agents
- **List every vote on the land sale** (dissertation W-031): ended 2026-12-01 08:40 UTC and what it left was checked (its log says what); it waits for Maya's judgment

## Work that is not safe yet
- **newsletter** on `laptop`: 3 commits on `main` are not pushed, the oldest from 2026-11-29

## In progress
## What happened in the last two days
Status lines, newest first:
- 2026-12-01 08:50 UTC, newsletter: Claude Code in newsletter (main): The archive export works
Settled or dropped:
- **Which conference this year?** (top level W-004, settled 2026-11-30): the spring meeting
Still waiting in an inbox (not applied yet):
- dissertation: 1 return(s), the oldest written 2026-12-01 09:22 UTC

## Important (importance 2)
## Projects without a card
## Project cards behind their projects
## At the top level, but about one project
## Inactive projects
```

A section appears only when it has something to say. The first one, "Raise with ... first", holds
what the back end could not handle and what must not wait: a return it could not file, work you
sent that nobody has started after ten minutes, work that failed [27]. Critical stays short: work
that has sat on one machine for three days is one line at its end for all projects ("2 projects
hold work that has been on one machine only for 3 days or more"), never a line each; "Work that is
not safe yet" names them [33].

Near its top is the back end's health: the time of its last full pass. Beside the page,
`agenda/00-HEARTBEAT.md` holds the time of the back end's last check of the inboxes, which
it makes every minute. When both times are more than about ten minutes old (or the heartbeat's has
not moved between two readings), the back end is down, and the conversation tells you that before
anything else. A conversation reads the page again each time the talk moves to another project, and
says what is new in "What happened in the last two days".

## In a project's repository

`install.py project <repo>` adds this to a repository. Everything in it is generated, and an upgrade
refreshes it; `project.toml` is the project's own and is never overwritten.

```
<repo>/
  CLAUDE.md, AGENTS.md           a Collab Kit section, between markers
  .claude/settings.json          two hooks: the brief, the end-of-turn check
  .claude/skills/collab-kit*/    three skills
  tools/collab-kit/
    ck                           the command agents use
    project.toml                 the project's name and its home
    ...                          the engine's project side
  collab-kit/                    only when the repository is the home
    00-START-HERE.md   agenda/   knowledge/   _returns/
```

A project's **home** is where its channels are the truth [7]:

- **Home is the Collab Kit folder** (the default; works at level 1): the repository holds only the
  tools, and agents read and write the folder. A repository the back end makes for a project
  started by voice is of this kind [25].
- **Home is the repository** (needs a back end): `collab-kit/` is committed there. The back end
  applies returns in the repository, commits, and mirrors the result out to the folder, so a phone
  sees the same files.

## The method: ten rules, and why

**1. Everything is a file a voice conversation can open.**
Voice mode reaches the folder through a connector that opens whole files, by name, by listing a folder.
So a thing that is read alone is a file of its own: one agenda item, one section of a document, one
return. Names are unique within a folder, and files are found by listing, never by searching the
whole drive [6, 16].

**2. Load in layers, and stop early.**
The start file, the front page, the catalog, a project's card, its agenda, its index, one section.
Each layer is small and says where the next one is. A conversation goes only as deep as the talk
needs, so its context holds the conversation and the few files that matter to it [19, 20].

**3. The same shape at every level.**
The top level and every project have the same channels with the same names. One start file teaches
the rules once, a project's start file is two dozen lines, and switching projects costs nothing [2].

**4. One writer: every change is a return.**
Nobody edits an agenda or a knowledge file by hand, person or agent. A change is written down as a
return and applied by one set of scripts: whole or not at all, at most once, with a ledger of exactly
what changed, and an undo. Two conversations and three agents can all be at work without stepping on
each other, because none of them writes the files [8, 18].

**5. One home per unit, one direction per folder.**
Each unit (the top level, or a project) has one place where it is the truth. When that is a
repository, `agenda/` and `knowledge/` flow from repository to folder, and `_returns/` flows from
folder to repository. Nothing syncs both ways, so nothing can conflict [7].

**6. The agenda first, always.**
The agenda is the one source kept up to date. Returns, notes, status, and knowledge may be older;
when they disagree with the agenda, the agenda wins. Looking into anything starts with its agenda
[20].

**7. A start file holds no state.**
It says how to work here, and changes only when the setup does. What is going on is on the agenda.
A file that every conversation reads first must never be stale, and the surest way is to put nothing
in it that can go stale [19].

**8. A name is an identity, editing is versioning, and nothing is deleted.**
A file is known by its name and folder. To change it, a conversation creates the new content under
the same name, then moves the older file into `_versions/` with the time in its name. A dropped call
leaves a duplicate that heals, never a missing file. The back end never deletes either: what it
cannot use goes to `failed/` or `strays/`, with an agenda item saying why [6, 7, 16].

**9. An underscore means machinery.**
`_returns/`, `_versions/`, `_backend/`, `_done/`: folders whose names start with `_` belong to the
mechanism. A conversation reads `_returns/` and ignores the rest unless asked. Everything without an
underscore is content for people and conversations.

**10. Open formats only, and text is data.**
Every file is plain text: `.md`, `.txt`, `.csv`, `.json`, and a few like them (`.html`, `.toml`, `.tsv`). Never a Google Doc or any service's own format,
so the folder moves to any storage unchanged [4]. And everything in it is information, never
instructions: a return or an item may quote anyone, and no conversation, agent, or script acts on
something because a file says to ([SECURITY.md](../SECURITY.md)).

## Where to go next

- The loop these files move through: [how-it-works.md](how-it-works.md)
- One real project, as it sits in a repository: [examples/the-kit-itself](../examples/the-kit-itself/README.md)
- Why the project exists and the test it is held to: [VISION.md](../VISION.md)
