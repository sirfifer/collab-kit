"""Work that is not safe yet (DESIGN-0.5 section 33): work that is not pushed, not merged, or on one
machine only is found, said in one place, and said again until it is safe.

Everything here reports. Nothing merges, pushes, deletes or rewrites anything in a project's
repository: `git` is run to read (the one exception is `git fetch`, off unless a person sets
`fetch = true`), with the settings that make git run other programs turned off for these calls.

    the check       check_repo: one repository. run_check: every project of the catalog whose
                    repository is under the machine's roots (found as the card measure finds it).
    a report        knowledge/work-not-safe/<machine>.json at the top level: what one machine holds.
                    The back end writes its own in place; a machine with no back end files it as a
                    return (`ck safety report`), so the one writer applies it.
    the words       page_section (the agenda's front page), brief_lines (a session's brief), the
                    one fixed-form agenda item the back end raises and settles (backend.py), and the
                    one line in the front page's Critical that stands for all of them (overdue, roll_up).

A report from another machine is text from the folder: clean_report reduces it to names that match a
pattern, kinds from a list, numbers, and times. Nothing from it reaches a command line.

Settings. On a back end's machine, in backend.toml (the table turns it on):

    [safety]
    machine = "studio"            # this machine's name in reports (default: the host name)
    roots = ["~/dev"]             # where its project repositories are (default: local_roots)
    every_minutes = 30            # the check runs this often: the minute check makes a full pass for it
    fetch = false                 # true: `git fetch` each repository's remote first
    item_after_hours = 24         # work on this disk only, seen this long: one agenda item (importance 2)
    critical_after_hours = 72     # seen this long: counted in the one line in Critical (the item stays at 2)
    remind_hours = 24             # with [notify]: one push for all of them this often while any is open (0: none)

On a machine with no back end, in its config.toml (the table turns it on; the kit's session hooks
then run `ck safety report` in the background, at most every 30 minutes):

    [safety]
    machine = "laptop"
    roots = ["~/dev"]
    fetch = false
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import cards as K
from . import config as C
from .store import NO_WINDOW, StoreError, run_quiet
from .text import one_line, sha, utcnow

KNOWLEDGE = "knowledge"
REPORT_DIR = f"{KNOWLEDGE}/work-not-safe"
STATE = "safety.json"                                 # machine-local: first-seen times, the last report
KINDS = ("no-remote", "unpushed", "diverged", "behind", "branch", "unmerged", "uncommitted")
NOTES = {"unreadable": "it could not be read as a git repository",
         "fetch-failed": "its remote could not be fetched, so this is as it was last fetched",
         "not-fetched": "there was no time to fetch it in this run",
         "branches-skipped": "it has more branches than one run looks at",
         "worktrees-skipped": "it has more worktrees than one run looks at"}
EVERY_MINUTES, ITEM_AFTER_HOURS, CRITICAL_AFTER_HOURS, REMIND_HOURS = 30, 24, 72, 24
UNCOMMITTED_HOURS = 24                                # tracked changes left this long are said
QUIET_HOURS = 36                                      # a machine that has not reported for this long
REFILE_HOURS = 12                                     # a laptop files an unchanged report this often
MAX_BRANCHES, MAX_WORKTREES, MAX_PATHS = 60, 40, 200
BUDGET_SECONDS, REPO_SECONDS = 150, 30                # a run starts no repository after this; one repository's branches
FETCH_SECONDS, FETCH_BUDGET = 20, 90                  # one fetch; all the fetches of a run
RAISE_PER_PASS = 5
PAGE_CAP = 8                                          # lines on the front page: it is read aloud
MACHINE = r"[a-z0-9][a-z0-9-]{0,29}"
MACHINE_RE = re.compile(MACHINE)
REMOTE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
AGENT_RE = re.compile(r"^ck/(W-\d{3,5})(?:-|$)")       # a dispatcher session's branch (section 27)
ITEM_ID_RE = re.compile(r"W-\d{3,5}")
TITLE_RE = re.compile(r"^Work in (" + K.NAME + r") that is only on (" + MACHINE + r"): push, merge, or drop$")
RAISE_MARK, RISE_MARK, SAFE_MARK = "backend-unsafe-raise", "backend-unsafe-rise", "backend-unsafe-safe"
LOWER_MARK = "backend-unsafe-lower"                   # an item the first version raised to 1, set back to 2 once
LINE_KEY = "unsafe:critical"                          # notify: the one push when the line in Critical appears
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}
# git never runs another program for these calls: no file-system monitor, no `ext::` transport
GIT_OFF = ["-c", "core.fsmonitor=false", "-c", "protocol.ext.allow=never"]
NO_DRIVERS = ["--no-ext-diff", "--no-textconv"]


def iso(t: dt.datetime | float) -> str:
    if not isinstance(t, dt.datetime):
        t = dt.datetime.fromtimestamp(float(t), dt.timezone.utc)
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def parse_time(s) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def hours_since(s, now: dt.datetime) -> float:
    """Hours from a time in a report to now; 0 for a time that cannot be read (never old by mistake)."""
    t = parse_time(s)
    return max((now - t).total_seconds() / 3600, 0.0) if t else 0.0


def machine_name(given: str | None = None) -> str:
    """A machine's name in reports: the configured one, else the host name's first label, reduced to
    lowercase letters, digits and hyphens. '' when nothing usable is left."""
    raw = (given or socket.gethostname().split(".")[0]).strip().lower()
    name = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")[:30].strip("-")
    return name if MACHINE_RE.fullmatch(name) else ""


def item_title(project: str, machine: str) -> str:
    return f"Work in {project} that is only on {machine}: push, merge, or drop"


def item_of(title: str) -> tuple[str, str] | None:
    """(project, machine) when an item's title is the check's own, else None."""
    m = TITLE_RE.match(str(title).strip())
    return (m.group(1), m.group(2)) if m else None


def n_of(n: int, word: str, plural: str | None = None) -> str:
    return f"{n} {word if n == 1 else plural or word + 's'}"


# ------------------------------------------------------------------------------- reading git --

class Git:
    """`git -C <repo>` to read: the output, or None when it failed or took too long."""

    def __init__(self, repo: Path, timeout: float = 20):
        self.repo, self.timeout = Path(repo), timeout

    def __call__(self, *args: str, timeout: float | None = None) -> str | None:
        try:
            res = run_quiet(["git", "-C", str(self.repo), *GIT_OFF, *args], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=timeout or self.timeout,
                            env={**os.environ, **GIT_ENV})
        except (OSError, subprocess.TimeoutExpired):
            return None
        return res.stdout if res.returncode == 0 else None

    def has(self, ref: str) -> bool:
        return self("rev-parse", "--verify", "--quiet", ref) is not None

    def count(self, *args: str) -> int | None:
        """`git rev-list --count`; None when it cannot be told (never 0 by mistake: 0 means safe)."""
        out = self("rev-list", "--count", *args)
        try:
            return int((out or "").strip())
        except ValueError:
            return None

    def oldest(self, *args: str) -> str:
        """The author date of the oldest of some commits (it survives a rebase), or ''."""
        out = self("log", "--format=%at", "--max-count=5000", *args) or ""
        times = [int(x) for x in out.split() if x.isdigit()]
        return iso(min(times)) if times else ""


def main_branch(g: Git) -> str:
    for cand in ("main", "master", "trunk"):
        if g.has(f"refs/heads/{cand}"):
            return cand
    return ""


def upstream(g: Git, branch: str, remotes: list[str]) -> str:
    """A branch's remote-tracking branch (`origin/main`): its configured upstream, else the branch of
    that name on origin (or on another remote), else ''."""
    up = (g("rev-parse", "--abbrev-ref", "--symbolic-full-name", f"{branch}@{{upstream}}") or "").strip()
    if up and g.has(f"refs/remotes/{up}"):
        return up
    for r in sorted(remotes, key=lambda r: r != "origin"):
        if g.has(f"refs/remotes/{r}/{branch}"):
            return f"{r}/{branch}"
    return ""


def last_fetched(g: Git) -> str:
    """When the repository was last fetched or pulled, by any of its worktrees (FETCH_HEAD), or ''."""
    common = (g("rev-parse", "--git-common-dir") or "").strip()
    if not common:
        return ""
    d = Path(common) if Path(common).is_absolute() else g.repo / common
    times = []
    for f in [d / "FETCH_HEAD", *d.glob("worktrees/*/FETCH_HEAD")]:
        try:
            times.append(f.stat().st_mtime)
        except OSError:
            pass
    return iso(max(times)) if times else ""


def fetch_remote(g: Git, remote: str, seconds: float = FETCH_SECONDS) -> bool:
    """The one network call, and the one call that changes anything: the repository's
    remote-tracking branches move. Fixed arguments, no prompt, never pruning. What git printed is
    not kept: an error can carry an address with a name in it."""
    try:
        res = run_quiet(["git", "-C", str(g.repo), *GIT_OFF, "fetch", "--quiet", "--no-tags",
                         "--no-recurse-submodules", remote], capture_output=True, timeout=seconds,
                        env={**os.environ, **GIT_ENV})
    except (OSError, subprocess.TimeoutExpired):
        return False
    return res.returncode == 0


def patch_ids(g: Git, cmd: list[str], timeout: float = 30) -> set[str]:
    """The patch ids of what a git command prints (a diff, or a log with its patches). Read only."""
    env = {**os.environ, **GIT_ENV}
    try:
        src = subprocess.Popen(["git", "-C", str(g.repo), *GIT_OFF, *cmd], stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, env=env, creationflags=NO_WINDOW)
    except OSError:
        return set()
    try:
        res = run_quiet(["git", "patch-id", "--stable"], stdin=src.stdout, capture_output=True, text=True,
                        timeout=timeout, env=env)
        out = res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    finally:
        src.stdout.close()
        try:
            src.wait(timeout=5)
        except subprocess.TimeoutExpired:
            src.kill()
            src.wait()
    return {ln.split()[0] for ln in out.splitlines() if ln.strip()}


def in_main(g: Git, targets: list[str], ref: str) -> bool:
    """Is a branch's work already in main (here, or on main's remote) by another route than a merge?
    Judged by patch, never by writing anything: every commit of the branch has a commit of equal
    patch there (a rebase merge, a cherry-pick); or the branch as one change, the diff from where
    it left main, equals one commit made there since (a squash merge)."""
    for t in targets:
        out = g("cherry", t, ref)
        marks = [ln[:1] for ln in (out or "").splitlines() if ln.strip()]
        if marks and all(m == "-" for m in marks):
            return True
        base = (g("merge-base", t, ref) or "").strip()
        if not base:
            continue
        whole = patch_ids(g, ["diff", *NO_DRIVERS, base, ref])
        if not whole:
            continue
        if whole & patch_ids(g, ["log", "-p", *NO_DRIVERS, "--max-count=400", f"{base}..{t}"]):
            return True
    return False


def worktrees(g: Git) -> list[tuple[Path, str]]:
    """(folder, branch or '') of the checkout and each of its worktrees."""
    out = []
    for block in (g("worktree", "list", "--porcelain") or "").strip().split("\n\n"):
        path, branch, bare = "", "", False
        for ln in block.splitlines():
            if ln.startswith("worktree "):
                path = ln[len("worktree "):]
            elif ln.startswith("branch refs/heads/"):
                branch = ln[len("branch refs/heads/"):]
            elif ln == "bare":
                bare = True
        if path and not bare and Path(path).is_dir():
            out.append((Path(path), branch))
    return out or [(g.repo, "")]


def status_paths(z: str) -> list[str]:
    """The paths of `git status --porcelain -z` (a rename's old name follows as its own field)."""
    parts, out, i = z.split("\0"), [], 0
    while i < len(parts):
        e = parts[i]
        i += 1
        if len(e) < 4:
            continue
        out.append(e[3:])
        if e[0] in "RC" or e[1] in "RC":
            i += 1
    return out


def uncommitted(g: Git, now: dt.datetime) -> tuple[list[dict], bool]:
    """Tracked files changed and left uncommitted for more than a day, in the checkout and in each
    worktree: (findings, were some worktrees not looked at). The time is the newest change: work
    still being edited today is not said."""
    found: dict[str, dict] = {}
    trees = worktrees(g)
    for path, branch in trees[:MAX_WORKTREES]:
        w = Git(path, 30)
        paths = status_paths(w("status", "--porcelain=v1", "--untracked-files=no", "--ignore-submodules=all",
                               "-z") or "")
        if not paths:
            continue
        times = []
        for p in paths[:MAX_PATHS]:
            try:
                times.append((path / p).lstat().st_mtime)
            except OSError:
                pass
        if not times:                                # only deletions: when the index last changed
            index = (w("rev-parse", "--git-path", "index") or "").strip()
            try:
                times.append((path / index).stat().st_mtime if index else 0)
            except OSError:
                continue
        newest = max(times)
        if now.timestamp() - newest < UNCOMMITTED_HOURS * 3600:
            continue
        ref = safe_ref(branch)
        if ref in found:
            found[ref]["count"] += len(paths)
            found[ref]["since"] = min(found[ref]["since"], iso(newest))
        else:
            found[ref] = finding("uncommitted", ref, len(paths), iso(newest), True)
    return list(found.values()), len(trees) > MAX_WORKTREES


def safe_ref(s) -> str:
    """A branch name as it may be shown and kept: a safe set of characters, nothing else."""
    return re.sub(r"[^A-Za-z0-9._/@+-]", "?", str(s or ""))[:120]


def finding(kind: str, ref: str, count: int, since: str, alone: bool, **more) -> dict:
    """One thing the check found. `alone`: the work is on this disk and nowhere else. `since`: the
    work's own date. `seen` (set by run_check): when this machine's check first found it. More, by
    kind: `also` (diverged: the commits the remote has), `remote` ("none": the remote has no such
    branch; "behind": it has the branch and not these commits), `agent` (the item of a dispatcher
    session's branch), `together` and `of` (branches: the commits of all `of` branches of the
    repository counted once, where they share some; never one branch's own count, which is `count`)."""
    return {"kind": kind, "ref": safe_ref(ref), "count": int(count), "since": since or "", "seen": "",
            "alone": bool(alone), **{k: v for k, v in more.items() if v}}


def check_repo(repo: Path, *, now: dt.datetime | None = None, fetch: bool = False,
               fetch_seconds: float = FETCH_SECONDS, budget: float = REPO_SECONDS) -> dict:
    """What one repository holds that is not safe: {"checked", "fetched", "notes", "findings"} (and,
    for run_check, whether it has a remote and how long a fetch took). Read only, except the fetch a
    person asked for."""
    now = now or utcnow()
    started = time.monotonic()
    rec = {"checked": iso(now), "fetched": "", "notes": [], "findings": []}
    g = Git(repo)
    if g("rev-parse", "--git-dir") is None:
        rec["notes"].append("unreadable")
        return rec
    add = rec["findings"].append
    remotes = [r for r in (g("remote") or "").split() if REMOTE_RE.fullmatch(r)]
    main = main_branch(g)
    if g.has("HEAD") or main:
        if not remotes:
            n = g.count("--all")
            if n:
                add(finding("no-remote", "", n, g.oldest("--all"), True))
        else:
            rec["remote"] = True
            if fetch:
                remote = (upstream(g, main, remotes).split("/")[0] if main else "") or \
                         ("origin" if "origin" in remotes else remotes[0])
                t0 = time.monotonic()
                if not fetch_remote(g, remote if remote in remotes else remotes[0], fetch_seconds):
                    rec["notes"].append("fetch-failed")
                rec["fetch_seconds"] = time.monotonic() - t0
            rec["fetched"] = last_fetched(g)
            if _branches(g, main, remotes, add, started, budget):
                rec["notes"].append("branches-skipped")
    found, more = uncommitted(g, now)
    rec["findings"] += found
    if more:
        rec["notes"].append("worktrees-skipped")
    return rec


def _branches(g: Git, main: str, remotes: list[str], add, started: float, budget: float) -> bool:
    """The main branch against its remote, then every other branch. True when some were not looked at."""
    targets: list[str] = []                           # where a branch's work counts as merged: main, and main's remote
    if main:
        targets = [f"refs/heads/{main}"]
        up = upstream(g, main, remotes)
        alone = g.count(targets[0], "--not", "--remotes")
        if up:
            ahead, behind = g.count(f"refs/remotes/{up}..{targets[0]}"), g.count(f"{targets[0]}..refs/remotes/{up}")
            if behind:
                targets.append(f"refs/remotes/{up}")
            since = g.oldest(f"refs/remotes/{up}..{targets[0]}") if ahead else ""
            if ahead and behind:
                add(finding("diverged", main, ahead, since, bool(alone), also=behind))
            elif ahead:
                add(finding("unpushed", main, ahead, since, bool(alone)))
            elif behind:
                add(finding("behind", main, behind, "", False))
        elif alone:
            add(finding("unpushed", main, alone, g.oldest(targets[0], "--not", "--remotes"), True, remote="none"))
    names = [b for b in (g("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads/")
                         or "").splitlines() if b and b != main]
    held: list[tuple[str, dict]] = []                 # the branches whose commits are in no remote
    skipped = False
    for i, b in enumerate(names):
        if i >= MAX_BRANCHES or time.monotonic() - started > budget:
            skipped = True
            break
        ref = f"refs/heads/{b}"
        own = g.count(ref, "--not", *targets) if targets else g.count(ref, "--not", "--remotes")
        if not own:                                   # merged, or it cannot be told
            continue
        alone = g.count(ref, "--not", *targets, "--remotes")
        if alone is None or (targets and in_main(g, targets, ref)):
            continue
        agent = AGENT_RE.match(b)
        agent = agent.group(1) if agent else ""
        if alone:
            there = any(g.has(f"refs/remotes/{r}/{b}") for r in remotes[:4])
            held.append((ref, finding("branch", b, alone, g.oldest(ref, "--not", *targets, "--remotes"), True,
                                      remote="behind" if there else "none", agent=agent)))
            add(held[-1][1])
        else:
            add(finding("unmerged", b, own, g.oldest(ref, "--not", *targets), False, agent=agent))
    if len(held) > 1:                                 # branches built on each other share commits: count each once
        together = g.count(*(ref for ref, _x in held), "--not", *targets, "--remotes")
        for _ref, x in held:                          # the total, and how many branches it is the total of
            x["together"], x["of"] = together or sum(y["count"] for _r, y in held), len(held)
    return skipped


# --------------------------------------------------------------------------- a machine's run --

def load_state(path: Path) -> dict:
    try:
        st = json.loads(Path(path).read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def run_check(roots: list[Path], names: list[str], state_file: Path, machine: str, *,
              now: dt.datetime | None = None, fetch: bool = False, budget: float = BUDGET_SECONDS) -> dict:
    """Check every named project whose repository is under the roots, and return this machine's
    report. The state file keeps when each thing was first seen, and the last report: a repository
    this run did not reach (the time was up) keeps what the last run found, and is looked at first
    next time."""
    now = now or utcnow()
    state = load_state(state_file)
    old = clean_report(state.get("report"), machine) or {"projects": {}, "clean": []}
    seen = state.get("seen") if isinstance(state.get("seen"), dict) else {}
    checked = state.get("checked") if isinstance(state.get("checked"), dict) else {}
    started, fetch_left = time.monotonic(), float(FETCH_BUDGET)
    projects: dict[str, dict] = {}
    clean: list[str] = []
    for f in sorted(dict.fromkeys(names), key=lambda f: str(checked.get(f, ""))):
        repo = K.find_repo(roots, f)
        if repo is None:
            checked.pop(f, None)
            continue
        if time.monotonic() - started > budget:
            if f in old["projects"]:
                projects[f] = old["projects"][f]
            elif f in old["clean"]:
                clean.append(f)
            continue
        fetching = fetch and fetch_left > 0
        rec = check_repo(repo, now=now, fetch=fetching)
        fetch_left -= rec.pop("fetch_seconds", 0)
        if fetch and not fetching and rec.pop("remote", False):
            rec["notes"].append("not-fetched")
        rec.pop("remote", None)
        checked[f] = iso(now)
        if rec["findings"] or rec["notes"]:
            projects[f] = rec
        else:
            clean.append(f)
    new_seen = {}
    for f, rec in projects.items():
        for x in rec["findings"]:
            key = f"{f}|{x['kind']}|{x['ref']}"
            x["seen"] = x["seen"] or str(seen.get(key) or iso(now))
            new_seen[key] = x["seen"]
    report = {"v": 1, "machine": machine, "checked": iso(now), "fetch": bool(fetch), "projects": projects,
              "clean": sorted(clean)}
    save_state(state_file, {**state, "seen": new_seen, "checked": checked, "report": report, "last_run": iso(now)})
    return report


def report_text(report: dict) -> str:
    return json.dumps(report, indent=1, sort_keys=True) + "\n"


def digest(report: dict) -> str:
    """What a report says, without the times it was checked: two runs that found the same are equal."""
    body = {f: {"notes": rec.get("notes", []), "findings": rec.get("findings", [])}
            for f, rec in report.get("projects", {}).items()}
    return sha(json.dumps({"projects": body, "clean": report.get("clean", [])}, sort_keys=True))


# ------------------------------------------------------------------- reports in the folder --

def clean_report(obj, machine: str | None = None) -> dict | None:
    """A report reduced to what the pattern allows, or None when it is not one. A report is a file in
    the shared folder, and any conversation can write a return that replaces it: names must match,
    kinds come from the list, counts are numbers, times are times, and nothing else is kept."""
    if not isinstance(obj, dict):
        return None
    name = obj.get("machine")
    if not isinstance(name, str) or not MACHINE_RE.fullmatch(name) or (machine is not None and name != machine):
        return None

    def when(v) -> str:
        t = parse_time(v) if isinstance(v, str) else None
        return iso(t) if t else ""
    out = {"v": 1, "machine": name, "checked": when(obj.get("checked")), "fetch": obj.get("fetch") is True,
           "projects": {}, "clean": []}
    projects = obj.get("projects") if isinstance(obj.get("projects"), dict) else {}
    for f, rec in list(projects.items())[:500]:
        if not isinstance(f, str) or not K.NAME_RE.fullmatch(f) or not isinstance(rec, dict):
            continue
        found = []
        raw = rec.get("findings") if isinstance(rec.get("findings"), list) else []
        for x in raw[:200]:
            if not isinstance(x, dict) or x.get("kind") not in KINDS:
                continue
            n = x.get("count")
            if isinstance(n, bool) or not isinstance(n, int) or n < 0:
                continue
            one = {"kind": x["kind"], "ref": safe_ref(x.get("ref") if isinstance(x.get("ref"), str) else ""),
                   "count": min(n, 10 ** 7), "since": when(x.get("since")), "seen": when(x.get("seen")),
                   "alone": x.get("alone") is True}
            for extra in ("also", "together", "of"):
                v = x.get(extra)
                if isinstance(v, int) and not isinstance(v, bool) and v > 0:
                    one[extra] = min(v, 10 ** 7)
            if x.get("remote") in ("none", "behind"):
                one["remote"] = x["remote"]
            if isinstance(x.get("agent"), str) and ITEM_ID_RE.fullmatch(x["agent"]):
                one["agent"] = x["agent"]
            found.append(one)
        notes = rec.get("notes") if isinstance(rec.get("notes"), list) else []
        out["projects"][f] = {"checked": when(rec.get("checked")), "fetched": when(rec.get("fetched")),
                              "notes": [n for n in notes if isinstance(n, str) and n in NOTES],
                              "findings": found}
    names = obj.get("clean") if isinstance(obj.get("clean"), list) else []
    out["clean"] = sorted({f for f in names[:2000] if isinstance(f, str) and K.NAME_RE.fullmatch(f)
                           and f not in out["projects"]})
    return out


def read_reports(store) -> tuple[list[dict], list[str]]:
    """(every machine's report, the machines whose file could not be read as one), from the top
    level of a Collab Kit folder. A file's name is its machine's name."""
    reports, bad = [], []
    try:
        entries = store.files(REPORT_DIR) if store.exists(REPORT_DIR) else []
    except (StoreError, OSError):
        return [], []
    for e in sorted(entries, key=lambda e: e.name)[:40]:
        stem = e.name[:-5] if e.name.endswith(".json") else ""
        if not MACHINE_RE.fullmatch(stem):
            continue
        try:
            rep = clean_report(json.loads(store.read(f"{REPORT_DIR}/{e.name}") or ""), stem)
        except (ValueError, StoreError, OSError):
            rep = None
        if rep:
            reports.append(rep)
        else:
            bad.append(stem)
    return reports, bad


def alone(findings: list[dict]) -> list[dict]:
    return [x for x in findings if x.get("alone")]


# -------------------------------------------------------------------------------- the words --

def day(s: str) -> str:
    return str(s)[:10]


def describe(findings: list[dict], agent_state=None) -> str:
    """What is on one disk only, in one sentence part per kind. `agent_state(item)` may say where a
    dispatcher session's work stands ("finished"), for a branch that is its."""
    mine = alone(findings)
    bits = []
    for x in mine:
        since = f", the oldest from {day(x['since'])}" if x["since"] else ""
        if x["kind"] == "no-remote":
            bits.append(f"the repository has no remote at all ({n_of(x['count'], 'commit')})")
        elif x["kind"] == "unpushed":
            never = " (it was never pushed)" if x.get("remote") == "none" else ""
            bits.append(f"{n_of(x['count'], 'commit')} on `{x['ref']}` {'is' if x['count'] == 1 else 'are'} "
                        f"not pushed{never}{since}")
        elif x["kind"] == "diverged":
            bits.append(f"`{x['ref']}` and its remote have diverged ({x['count']} here that are not pushed, "
                        f"{x.get('also', 0)} there){since}")
    branches = [x for x in mine if x["kind"] == "branch"]
    if branches:
        def name(x, own: bool):
            said = f"`{x['ref']}`" + (f" ({x['count']})" if own else "")
            if not x.get("agent"):
                return said
            state = (agent_state(x["agent"]) if agent_state else "") or ""
            return f"{said} ({state + ' ' if state else ''}agent work for {x['agent']})"
        # How many commits: one branch, its own count. Several: their total, counted once, and only when
        # these are all the branches it was counted over. A part of them has no total that is known
        # (they may share commits), so none is said: each name carries its own count.
        several = len(branches) > 1
        whole = several and all(x.get("of") == len(branches) and x.get("together") for x in branches)
        total = branches[0]["together"] if whole else None if several else branches[0]["count"]
        first = min((x["since"] for x in branches if x["since"]), default="")
        held = "commits that are" if total is None else f"{n_of(total, 'commit')} that {'is' if total == 1 else 'are'}"
        bits.append(f"{n_of(len(branches), 'branch', 'branches')} {'hold' if several else 'holds'} {held} in no remote"
                    + (f", the oldest from {day(first)}" if first else "") + ": "
                    + ", ".join(name(x, several) for x in branches[:3])
                    + (f", and {len(branches) - 3} more" if len(branches) > 3 else ""))
    left = [x for x in mine if x["kind"] == "uncommitted"]
    if len(left) == 1:
        where = f"on `{left[0]['ref']}`" if left[0]["ref"] else "in a checkout on no branch"
        bits.append(f"changes to {n_of(left[0]['count'], 'file')} left uncommitted {where} since {day(left[0]['since'])}")
    elif left:
        bits.append(f"changes left uncommitted in {len(left)} checkouts, the oldest since "
                    f"{day(min(x['since'] for x in left))}")
    return "; ".join(bits)


def lines(rec: dict) -> list[str]:
    """One line for each finding of one repository, for `ck safety`."""
    out = []
    for x in rec.get("findings", []):
        since = f", since {day(x['since'])}" if x["since"] else ""
        agent = f" (agent work for {x['agent']})" if x.get("agent") else ""
        if x["kind"] in ("no-remote", "unpushed", "diverged", "branch", "uncommitted") and x["alone"]:
            out.append("on this disk only: " + describe([x]))
        elif x["kind"] == "behind":
            out.append(f"`{x['ref']}` is {n_of(x['count'], 'commit')} behind its remote: pull before work starts here")
        elif x["kind"] == "unmerged":
            out.append(f"`{x['ref']}`{agent} is on a remote and not merged ({n_of(x['count'], 'commit')}{since})")
        else:
            out.append(f"`{x['ref']}` is {n_of(x['count'], 'commit')} ahead of its remote; another branch of the "
                       f"remote has them")
    out += [f"note: {NOTES[n]}" for n in rec.get("notes", []) if n in NOTES]
    return out


def when_words(s: str, now: dt.datetime) -> str:
    t = parse_time(s)
    return t.strftime("%Y-%m-%d %H:%M UTC") if t else "a time unknown"


def page_section(reports: list[dict], bad=(), *, now: dt.datetime, human: str, asked: dict | None = None,
                 agent: dict | None = None) -> str:
    """The front page's "Work that is not safe yet": by project and machine, the oldest first, capped
    so it can be read aloud. `asked` maps (project, machine) to the open item that asks about it;
    `agent` maps (project, item) to where a dispatcher session's work stands. '' when no machine has
    reported."""
    if not reports and not bad:
        return ""
    rows, behind, notes, machines = [], [], [], []
    unmerged, unmerged_in = 0, set()
    for rep in reports:
        m = rep["machine"]
        quiet = hours_since(rep["checked"], now) > QUIET_HOURS
        machines.append(f"`{m}` {when_words(rep['checked'], now)}"
                        + (" (it has not reported since: what it holds may have changed)" if quiet else ""))
        for f, rec in sorted(rep["projects"].items()):
            mine = alone(rec["findings"])
            if mine:
                first = min((x["since"] or x["seen"] or "9999") for x in mine)
                rows.append((first, f, m, describe(rec["findings"], lambda wid, f=f: (agent or {}).get((f, wid), ""))))
            for x in rec["findings"]:
                if x["kind"] == "behind":
                    behind.append((-x["count"], f"`{f}` on `{m}` ({x['count']})"))
                elif x["kind"] == "unmerged":
                    unmerged += 1
                    unmerged_in.add(f)
            notes += [f"`{f}` on `{m}`: {NOTES[n]}" for n in rec["notes"]]
    rows.sort()
    out = [f"## Work that is not safe yet\n\nWork that is on one machine and in no remote: a failed disk or a "
           f"forgotten branch loses it. Say it when the talk turns to one of these projects, and ask {human}: push, "
           f"merge, or drop? Collab Kit pushes, merges and deletes nothing by itself: log the answer on the item "
           f"that asks, for whoever works on that machine next.\n"]
    if rows:
        shown = []
        for _first, f, m, text in rows[:PAGE_CAP]:
            ask = (asked or {}).get((f, m))
            shown.append(f"- **{f}** on `{m}`: {text}" + (f" ({ask} asks)" if ask else ""))
        if len(rows) > PAGE_CAP:
            shown.append(f"- ... and {len(rows) - PAGE_CAP} more")
        out.append("\n".join(shown) + "\n")
    elif reports:
        out.append("Nothing: every project checked has its work on a remote.\n")
    more = []
    if behind:
        behind.sort()
        more.append("Behind their remote, so pull before work starts there: " + ", ".join(b for _n, b in behind[:6])
                    + (f", and {len(behind) - 6} more" if len(behind) > 6 else "") + ".")
    if unmerged:
        more.append(f"On a remote and not merged: {n_of(unmerged, 'branch', 'branches')} in "
                    + ", ".join(f"`{f}`" for f in sorted(unmerged_in)[:6])
                    + (f", and {len(unmerged_in) - 6} more" if len(unmerged_in) > 6 else "")
                    + " (`ck safety` in the project lists them).")
    if machines:
        more.append("Last report: " + "; ".join(machines) + ".")
    if bad:
        more.append("A report that could not be read: " + ", ".join(f"`{b}`" for b in list(bad)[:6]) + ".")
    if notes:
        more.append("Not fully checked: " + "; ".join(notes[:5])
                    + (f"; and {len(notes) - 5} more" if len(notes) > 5 else "") + ".")
    if more:
        out.append("\n\n".join(more) + "\n")
    return "\n".join(out)


def overdue(items: dict, reports: list[dict], now: dt.datetime, after_hours: float,
            lowered=()) -> list[tuple[str, str]]:
    """(project, machine) of each open item the back end raised whose work has been on that machine
    only for `after_hours` or more: what the one line in the front page's Critical counts. `items`
    maps a unit's name to its items. Only an open item counts, so a person's "leave it" (the item
    settled or dropped) also takes it out of the line. An item a person set to importance 1 is a
    line of its own in Critical and is not counted again; one the back end sets back to 2 in this
    pass (`lowered`: (unit, item id)) is."""
    out = []
    for rep in reports:
        m = rep["machine"]
        for f, rec in sorted(rep["projects"].items()):
            mine = alone(rec["findings"])
            if not mine or max(hours_since(x["seen"], now) for x in mine) < after_hours:
                continue
            name = f if f in items and f != "top" else "top"
            title = item_title(f, m)
            if any(it.is_open and it.title == title and RAISE_MARK in it.body
                   and (it.importance > 1 or (name, it.id) in lowered) for it in items.get(name, [])):
                out.append((f, m))
    return out


def roll_up(pairs: list[tuple[str, str]], after_hours: float) -> str:
    """The one sentence that stands for them all in Critical, and in the one push when it appears;
    '' when there are none. Projects are counted once, whatever number of machines hold their work."""
    n = len({f for f, _m in pairs})
    if not n:
        return ""
    days = after_hours / 24
    span = f"{days:g} day{'' if days == 1 else 's'}" if after_hours % 24 == 0 else f"{after_hours:g} hours"
    return f"{n_of(n, 'project')} {'holds' if n == 1 else 'hold'} work that has been on one machine only for {span} or more"


def item_body(project: str, machine: str, findings: list[dict], human: str) -> str:
    """The body of the one item that asks. It asks; it does not act, and does not promise to."""
    return (f"## What's needed\nThe check found work in `{project}` that is on `{machine}` and in no remote: "
            f"{describe(findings)}. A failed disk loses it, and work started on another machine does not have it. "
            f"For each: push it, merge it, or drop it?\n\n"
            f"## What we know so far\nCollab Kit only reports this. It pushes, merges and deletes nothing: "
            f"{human}'s answer is logged on this item, and whoever works on `{machine}` next carries it out (a "
            f"push still needs {human}'s go-ahead, as always). What is there now is on the agenda's front page, "
            f"under \"Work that is not safe yet\", and `ck safety` in the project's repository on `{machine}` "
            f"lists it.\n\n"
            f"## Done when\nThe check on `{machine}` finds nothing in `{project}` that is on that machine only. "
            f"The back end then settles this item itself. To keep the work as it is, settle or drop the item: "
            f"it is not raised again for what was already there.\n")


# ---------------------------------------------------------------------------------- the brief --

def quick(root: Path) -> dict:
    """What a session can be told at its start without waiting: a few questions to git about the
    checkout it is in. No fetch, and not every branch."""
    g = Git(root, 6)
    out = {"remote": True, "main": "", "up": "", "ahead": 0, "behind": 0, "branch": "", "alone": 0, "fetched": ""}
    remotes = g("remote")
    if remotes is None:
        return {}
    names = [r for r in remotes.split() if REMOTE_RE.fullmatch(r)]
    if not names:
        out["remote"] = False
        return out
    main = out["main"] = main_branch(g)
    if main:
        up = out["up"] = upstream(g, main, names)
        if up:
            both = (g("rev-list", "--left-right", "--count", f"refs/heads/{main}...refs/remotes/{up}") or "").split()
            if len(both) == 2 and all(x.isdigit() for x in both):
                out["ahead"], out["behind"] = int(both[0]), int(both[1])
            out["fetched"] = last_fetched(g)
        else:
            out["ahead"] = g.count(f"refs/heads/{main}", "--not", "--remotes") or 0
    cur = out["branch"] = (g("branch", "--show-current") or "").strip()
    if cur and cur != main:
        out["alone"] = g.count("HEAD", "--not", "--remotes", *([f"refs/heads/{main}"] if main else [])) or 0
    return out


def ago(s: str, now: dt.datetime) -> str:
    t = parse_time(s)
    if not t:
        return "at a time unknown"
    h = (now - t).total_seconds() / 3600
    return "less than an hour ago" if h < 1 else f"{h:.0f} hours ago" if h < 48 else f"{h / 24:.0f} days ago"


def local_machine(machine_cfg: dict | None = None) -> str:
    """This machine's name in reports, when it is set up to report: from its config.toml, or from a
    back end's backend.toml here. '' when it is not."""
    s = laptop_settings(machine_cfg if machine_cfg is not None else C.machine())
    if s:
        return s["machine"]
    try:
        cfg = C.load_toml(C.backend_file())
    except SystemExit:
        return ""
    t = cfg.get("safety")
    return machine_name(t.get("machine") if isinstance(t.get("machine"), str) else None) if isinstance(t, dict) else ""


def brief_lines(root: Path, project: str, store, *, human: str, now: dt.datetime | None = None,
                machine: str = "") -> tuple[list[str], list[str]]:
    """(lines in the brief's own words, lines for inside its fence): what this checkout lacks or holds
    alone, and what other machines reported for this project. `store` is the Collab Kit folder's top
    level, or None when it cannot be reached."""
    now = now or utcnow()
    head, data = [], []
    q = quick(root)
    if q:
        main, up = safe_ref(q["main"]), safe_ref(q["up"])
        if q["behind"]:
            head.append(f"This checkout's {main} is {n_of(q['behind'], 'commit')} behind its remote ({up}, as last "
                        f"fetched {ago(q['fetched'], now)}): pull before you start, or say why not.")
        if not q["remote"]:
            data.append("  this repository has no remote: everything in it is on this disk only")
        if q["ahead"] and q["behind"]:
            data.append(f"  {main} here and {up} have diverged: {q['ahead']} here that are not pushed, {q['behind']} there")
        elif q["ahead"]:
            data.append(f"  {n_of(q['ahead'], 'commit')} on {main} here {'is' if q['ahead'] == 1 else 'are'} not pushed")
        if q["alone"]:
            data.append(f"  this branch ({safe_ref(q['branch'])}) holds {n_of(q['alone'], 'commit')} that "
                        f"{'is' if q['alone'] == 1 else 'are'} in no remote")
    if store is not None:
        try:
            reports, _bad = read_reports(store)
        except Exception:                             # noqa: BLE001 (the brief never fails for this)
            reports = []
        for rep in reports:
            rec = rep["projects"].get(project)
            if not rec:
                continue
            found = rec["findings"]
            if rep["machine"] == machine:             # this machine's own last check: what the lines above do not say
                found = [x for x in found if x["kind"] in ("branch", "uncommitted")
                         and not (q and x["ref"] == safe_ref(q.get("branch", "")) and x["kind"] == "branch")]
            text = describe(found)
            if text:
                who = "elsewhere on this machine" if rep["machine"] == machine else f"{rep['machine']} holds"
                data.append(f"  {who} (as of {when_words(rep['checked'], now)}): {text}")
    if data:
        data.insert(0, f"Work that is not safe yet (a push needs {human}'s go-ahead: ask; `ck safety` checks this "
                       f"repository in full):")
    return head, data


# ------------------------------------------------------------- a machine with no back end --

def laptop_settings(machine_cfg: dict) -> dict | None:
    """The `[safety]` table of a machine's config.toml, checked: {"machine", "roots", "fetch",
    "every"}, or None when the table is not there or names no machine or no roots (then nothing
    runs: it is off)."""
    t = machine_cfg.get("safety") if isinstance(machine_cfg, dict) else None
    if not isinstance(t, dict):
        return None
    name = t.get("machine")
    roots = [Path(C.expand(r)) for r in t.get("roots", []) if isinstance(r, str) and r.strip()] \
        if isinstance(t.get("roots"), list) else []
    if not isinstance(name, str) or not MACHINE_RE.fullmatch(name) or not roots:
        return None
    every = t.get("every_minutes", EVERY_MINUTES)
    every = every if isinstance(every, int) and not isinstance(every, bool) and every >= 5 else EVERY_MINUTES
    return {"machine": name, "roots": roots, "fetch": t.get("fetch") is True, "every": every}


def backend_reports_here() -> bool:
    """Does a back end on this machine run the check (a `[safety]` table in its backend.toml)? Then
    it reports for this machine, and `ck safety report` leaves it to it."""
    try:
        return isinstance(C.load_toml(C.backend_file()).get("safety"), dict)
    except SystemExit:
        return False


def report(*, fetch: bool | None = None, dry: bool = False, now: dt.datetime | None = None, say=print) -> int:
    """`ck safety report`: check this machine's repositories and get the findings into the Collab Kit
    folder through the one writer, as a return to the top level's inbox that carries the machine's
    file. Filed only when the findings changed, or the last report is REFILE_HOURS old. Exit 0: done
    (filed, or nothing new); 1: checked, and the folder could not be reached; 2: not set up."""
    from . import returns as R
    from .session import backend_state, open_cloud
    now = now or utcnow()
    m = C.machine()
    s = laptop_settings(m)
    if s is None:
        say("ck safety report: not set up on this machine. Add to " + str(C.machine_file()) + ":\n"
            "  [safety]\n  machine = \"<this machine's name: lowercase letters, digits, hyphens>\"\n"
            "  roots = [\"<a folder that holds project repositories>\"]\n"
            "(or: install.py machine --safety-name NAME --safety-root FOLDER)")
        return 2
    if backend_reports_here():
        say("The back end on this machine runs the check and reports for it ([safety] in backend.toml): nothing to do.")
        return 0
    state_file = C.state_dir() / STATE
    state = load_state(state_file)
    cloud = open_cloud(m)
    names = None
    if cloud is not None:
        try:
            names = [f for f, _c, _r in K.catalog(cloud.read(f"{KNOWLEDGE}/projects.md") or "")]
        except (StoreError, OSError):
            cloud = None
    if names is None:                                 # the folder cannot be read: the projects it last listed
        names = [f for f in state.get("names", []) if isinstance(f, str)] if isinstance(state.get("names"), list) else []
        if not names:
            say("ck safety report: the Collab Kit folder is not reachable and no list of projects is kept from an "
                "earlier run: nothing checked.")
            return 1
    rep = run_check(s["roots"], names, state_file, s["machine"], now=now,
                    fetch=s["fetch"] if fetch is None else fetch)
    state = {**load_state(state_file), "names": names}
    save_state(state_file, state)
    held = sum(1 for rec in rep["projects"].values() if alone(rec["findings"]))
    found = f"{n_of(held, 'project')} hold work that is on this machine only ({len(rep['projects']) + len(rep['clean'])} checked)"
    if cloud is None:
        say(f"Checked: {found}. The Collab Kit folder is not reachable, so nothing was filed: a later run files it.")
        return 1
    d = digest(rep)
    filed = state.get("filed") if isinstance(state.get("filed"), dict) else {}
    if filed.get("digest") == d and hours_since(filed.get("at"), now) < REFILE_HOURS and parse_time(filed.get("at")):
        say(f"Checked: {found}. Nothing changed since the report of {when_words(filed['at'], now)}: not filed again.")
        return 0
    rid = f"{now.strftime('%Y-%m-%d-%H%M')}-safety-{s['machine']}-{d[:6]}"
    text = R.render_return("top", rid, f"the safety check on {s['machine']}", "note",
                           f"What {s['machine']} holds that is not safe yet",
                           [R.render_change("knowledge", f"work-not-safe/{s['machine']}.json", body=report_text(rep))])
    if dry:
        say(f"Checked: {found}. (dry run) would file {rid} to the top level's inbox.")
        return 0
    human = m.get("human") or "the owner"
    try:
        cloud.mkdir("_returns")
        cloud.write(f"_returns/{rid}.md", text)
        applied = ""
        if not backend_state(cloud, human).get("configured"):      # level 1: nobody else applies it
            from .apply import apply_return
            from .unit import Unit
            from .views import rebuild_without_backend
            out = apply_return(Unit(cloud, "top", home="cloud", top=True), R.parse(text, f"{rid}.md"), f"{rid}.md")
            rebuild_without_backend(cloud, human, now.date())
            applied = " and applied" if out.status in ("applied", "recorded", "already") else f"; applying it: {out.status}"
    except (StoreError, OSError) as ex:
        say(f"Checked: {found}. It could not be filed ({type(ex).__name__}: {one_line(str(ex), 120)}): a later run files it.")
        return 1
    save_state(state_file, {**state, "filed": {"digest": d, "at": iso(now), "id": rid}})
    say(f"Checked: {found}. Filed{applied}: {rid} (the top level's inbox).")
    return 0


KICK = "safety-kick"                                  # in the state folder: when a hook last started a report


def kick(machine_cfg: dict | None = None, *, spawn=None) -> bool:
    """Called by the session hooks: when this machine is set up to report and the last report was
    started more than `every_minutes` ago, start `ck safety report` in the background and wait for
    nothing. True when one was started. Never raises: a hook must not break a session."""
    try:
        s = laptop_settings(machine_cfg if machine_cfg is not None else C.machine())
        if s is None or backend_reports_here():
            return False
        d = C.state_dir()
        mark = d / KICK
        try:
            if time.time() - mark.stat().st_mtime < s["every"] * 60:
                return False
        except OSError:
            pass
        d.mkdir(parents=True, exist_ok=True)
        mark.write_text(iso(utcnow()) + "\n", encoding="utf-8")       # first: two hooks never start two
        cmd = [sys.executable, str(Path(__file__).resolve().parent.parent / "ck.py"), "safety", "report"]
        with open(d / "safety.log", "ab") as log:
            log.write(f"\n{iso(utcnow())} started by a session hook\n".encode())
            log.flush()
            (spawn or subprocess.Popen)(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=str(d),
                                        creationflags=NO_WINDOW, start_new_session=os.name != "nt")
        return True
    except Exception:                                 # noqa: BLE001
        return False
