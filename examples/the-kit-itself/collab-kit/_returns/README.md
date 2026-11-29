# _returns: the inbox of collab-kit

Every change to this unit's agenda or knowledge arrives here first, as a return (format: the
top-level `00-START-HERE.md`, "Changing anything: write a return"). Returns here say
`Project: collab-kit`, and only what is about this unit belongs here (the start file, "Where a thing
goes"). A return marked `State: dispatched`, and any `Type: task` return from the person,
is work sent to an agent: the back end makes an agenda item that carries all of it and says where
the work stands.

- `applied/`: returns that were applied, each with its ledger (`<id>.ledger.json`).
- `failed/`: returns that could not be applied as written; each has an agenda item saying why.
- `strays/`: files that do not belong here (another project's return, a Google Doc, anything else);
  each has an agenda item.

Nothing here is ever deleted by the back end.
