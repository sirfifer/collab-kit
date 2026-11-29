#!/usr/bin/env python3
"""The install walk-through, scripted: three newcomers install Collab Kit for real, and every result
they are promised is checked (docs/install-walkthrough.md).

Nothing is mocked inside the kit. Each person gets a home folder of their own in a temporary
directory, and the commands they would type run as subprocesses: `install.py setup`, the installed
`tools/collab-kit/ck`, the session-start hook as Claude Code calls it, a back end pass. Only the
outside world is simulated:

- **Google Drive for desktop** is a folder at `~/Library/CloudStorage/GoogleDrive-<account>/My Drive`
  in that home, which is where the real one appears on a Mac (the installer finds it the same way).
- **The phone** is a return written straight into an inbox, as the Claude app's Drive connector
  writes one, dated three minutes back so it counts as settled.
- **rclone** is `tests/fake_rclone.py`, which maps a remote onto a folder with rclone's output shapes:
  the back end machine reaches the same Drive folder through it, as the author's Mac Studio does.

Run it: `python3 tests/install_walkthrough.py` (a report per person, exit 1 on any failure; `--keep`
leaves the sandbox to look at). The unit tests run it too (`tests/test_install_walkthrough.py`), so
CI runs it on Windows, macOS and Linux. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
PY = sys.executable
SETTLED = 180            # seconds: a phone's return older than the engine's settle time (120 s)


@dataclass
class Step:
    what: str
    ok: bool
    detail: str = ""


@dataclass
class Persona:
    name: str
    who: str
    steps: list[Step] = field(default_factory=list)

    def check(self, what: str, ok: bool, detail: str = "") -> bool:
        self.steps.append(Step(what, bool(ok), detail if not ok else ""))
        return bool(ok)

    @property
    def ok(self) -> bool:
        return all(s.ok for s in self.steps)


class Machine:
    """One person's computer: a home folder, and the environment their commands run in."""

    def __init__(self, base: Path, label: str):
        self.home = base / label
        self.home.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("COLLAB_KIT_", "XDG_", "CLAUDE_", "FAKE_RCLONE_", "RCLONE_"))}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                   APPDATA=str(self.home / "AppData" / "Roaming"),
                   LOCALAPPDATA=str(self.home / "AppData" / "Local"),
                   GIT_AUTHOR_NAME="Walk Through", GIT_AUTHOR_EMAIL="walk@example.com",
                   GIT_COMMITTER_NAME="Walk Through", GIT_COMMITTER_EMAIL="walk@example.com",
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(self.home / ".gitconfig"))
        self.env = env

    def drive(self, account: str) -> Path:
        d = self.home / "Library" / "CloudStorage" / f"GoogleDrive-{account}" / "My Drive"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def run(self, *args: str, cwd: Path | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([str(a) for a in args], cwd=cwd or self.home, env=self.env, input=stdin,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)

    def install(self, *args: str) -> subprocess.CompletedProcess:
        return self.run(PY, KIT / "install.py", *args, stdin="")

    def ck(self, repo: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return self.run(PY, repo / "tools" / "collab-kit" / "ck.py", *args, cwd=repo, stdin=stdin)

    def repo(self, name: str) -> Path:
        r = self.home / "code" / name
        r.mkdir(parents=True)
        self.run("git", "init", "-q", "-b", "main", cwd=r)
        (r / "README.md").write_text(f"# {name}\n", encoding="utf-8")
        self.run("git", "add", "-A", cwd=r)
        self.run("git", "commit", "-q", "-m", "start", cwd=r)
        return r


def phone_writes(folder: Path, rel: str, text: str) -> Path:
    """What the Claude app's Drive connector does: a new plain file in an inbox (settled: older than
    the time a sync may still be under way)."""
    p = folder / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    t = time.time() - SETTLED
    os.utime(p, (t, t))
    return p


def item_files(agenda: Path) -> list[Path]:
    return sorted(p for p in agenda.glob("W-*.md")) if agenda.is_dir() else []


def out(res: subprocess.CompletedProcess) -> str:
    return (res.stdout + res.stderr).strip()[-600:]


# ------------------------------------------------------------------------------ the people --

def maya(base: Path) -> Persona:
    """Phone first, not a developer: the folder alone (level 1)."""
    p = Persona("Maya", "phone first, the folder alone (level 1): one command on a computer, then only the phone")
    m = Machine(base, "maya")
    drive = m.drive("maya@example.com")
    res = m.install("setup", "--yes", "--human", "Maya")
    if not p.check("install.py setup finds her Drive and finishes", res.returncode == 0, out(res)):
        return p
    folder = drive / "collab-kit"
    p.check("it tells her the Google account the Claude app must use", "maya@example.com" in res.stdout, out(res))
    p.check("it ends with the exact line to paste into the Claude app",
            "first open 00-START-HERE.md in my Google Drive folder 'collab-kit'" in res.stdout, out(res))
    start = folder / "00-START-HERE.md"
    p.check("the folder has its start file, written for her", start.is_file() and
            "You are working with Maya" in start.read_text(encoding="utf-8"))
    # Every path the start file tells a conversation to open must exist on day one.
    for rel in ("agenda/00-PRESSING.md", "knowledge/projects.md", "knowledge/status.md", "_returns", "wip", "agenda"):
        p.check(f"the start file's `{rel}` exists", (folder / rel).exists())
    texts = {f: f.read_text(encoding="utf-8") for f in folder.rglob("*.md")}
    p.check("every file is plain Markdown with nothing left unfilled",
            all("{{" not in t for t in texts.values()), ", ".join(str(f) for f, t in texts.items() if "{{" in t))
    p.check("no back end yet: the start file tells the conversation to apply its own changes",
            "No back end runs for this folder" in start.read_text(encoding="utf-8"))
    wip = [f.name for f in (folder / "wip").iterdir() if f.name.lower() != "readme.md"]
    p.check("no leftover notes in wip/ that a conversation would report as an unfinished thread", not wip, str(wip))
    p.check("the front page says nothing is pressing yet",
            "Nothing is due" in (folder / "agenda" / "00-PRESSING.md").read_text(encoding="utf-8"))
    p.check("nothing was written outside her home and her Drive folder",
            not (m.home / ".claude").exists(), "~/.claude was touched without --user-hooks")
    again = m.install("setup", "--yes", "--human", "Maya")
    p.check("running setup again keeps her folder as it is",
            again.returncode == 0 and "already a Collab Kit folder" in again.stdout, out(again))
    return p


def priya(base: Path) -> Persona:
    """A developer with Claude Code in a repository; no always-on machine (level 1 plus a project)."""
    p = Persona("Priya", "a developer: the folder, and the kit in her repository so Claude Code sessions take part")
    m = Machine(base, "priya")
    drive = m.drive("priya@example.com")
    repo = m.repo("garden-planner")
    early = m.install("project", str(repo), "--about", "x")
    p.check("installing a project before setup is refused and writes nothing",
            early.returncode != 0 and not (repo / "tools").exists(), out(early))
    res = m.install("setup", "--yes", "--human", "Priya", "--repo", str(repo),
                    "--about", "Plans the beds and the watering", "--spoken", "the garden")
    if not p.check("install.py setup with her repository finishes", res.returncode == 0, out(res)):
        return p
    folder = drive / "collab-kit"
    unit = folder / "projects" / "garden-planner" / "collab-kit"
    p.check("the project's folder is made in Drive", (unit / "00-START-HERE.md").is_file())
    catalog = (folder / "knowledge" / "projects.md").read_text(encoding="utf-8")
    p.check("the project is in the catalog, live, with what she calls it",
            "garden-planner" in catalog and "live" in catalog and "the garden" in catalog, catalog[-400:])
    changed = m.run("git", "status", "--porcelain", cwd=repo).stdout.split("\n")
    tops = sorted({ln[3:].split("/")[0] for ln in changed if ln.strip()})
    p.check("the repository gains only the kit's files", tops == [".claude", "AGENTS.md", "CLAUDE.md", "tools"], str(tops))
    m.run("git", "add", "-A", cwd=repo)
    m.run("git", "commit", "-q", "-m", "Install Collab Kit", cwd=repo)
    doc = m.ck(repo, "doctor")
    p.check("ck doctor passes", doc.returncode == 0 and "All checks pass" in doc.stdout, out(doc))
    hook = m.ck(repo, "hook", "session-start",
                stdin=json.dumps({"session_id": "walk-1", "source": "startup", "cwd": str(repo)}))
    brief = hook.stdout
    p.check("a Claude Code session opens with the brief", hook.returncode == 0 and "garden-planner" in brief, out(hook))
    p.check("the brief reports no unfinished voice thread on a new project", "Unfinished voice threads" not in brief, brief[-500:])
    ask = m.ck(repo, "ask", "Which beds get the tomatoes?", "--kind", "decision")
    items = item_files(unit / "agenda")
    p.check("an agent's question lands on her agenda at once (no back end: applied by ck)",
            ask.returncode == 0 and len(items) == 1 and "tomatoes" in items[0].read_text(encoding="utf-8"), out(ask))
    if items:
        wid = items[0].name[:5]
        phone_writes(unit, "_returns/2026-11-23-0900-tomatoes.md",
                     f"Project: garden-planner\nFrom: Priya\nType: decision\nTopic: the tomatoes\n\nChanges v1:\n"
                     f"settle {wid} \"tomatoes\" outcome=\"South beds: the north ones get under four hours of sun.\"\nEnd.\n")
        ap = m.ck(repo, "apply")
        item = items[0].read_text(encoding="utf-8")
        p.check("her spoken answer, filed from the phone, is applied by `ck apply`",
                ap.returncode == 0 and 'status = "settled"' in item and "South beds" in item, out(ap) + item[-300:])
        p.check("the phone's return is moved to applied/, with its ledger",
                any(unit.glob("_returns/applied/*tomatoes*.ledger.json")))
    check = m.install("project", str(repo), "--dry-run", "--check")
    p.check("the install is current (project --dry-run --check exits 0)", check.returncode == 0, out(check))
    return p


def richard(base: Path) -> Persona:
    """The full setup: a laptop with the synced folder, and an always-on machine whose back end reaches
    the same Drive folder through rclone and files every return."""
    p = Persona("Richard", "the full setup: a laptop, and an always-on back end reaching Drive through rclone")
    laptop, studio = Machine(base, "laptop"), Machine(base, "studio")
    drive = laptop.drive("richard@example.com")
    repo = laptop.repo("tide-tables")
    res = laptop.install("setup", "--yes", "--human", "Richard", "--repo", str(repo),
                         "--about", "Catalogs recordings from the old hard disk recorders", "--spoken", "the vault")
    if not p.check("the laptop's setup finishes", res.returncode == 0, out(res)):
        return p
    folder = drive / "collab-kit"
    # rclone on the always-on machine: a remote "gdrive" whose root is the Collab Kit folder
    fake_root = base / "rclone-remotes"
    (fake_root / "gdrive").parent.mkdir(parents=True, exist_ok=True)
    try:
        (fake_root / "gdrive").symlink_to(folder, target_is_directory=True)
    except (OSError, NotImplementedError):          # Windows without symlink rights: share by copy-back
        shutil.copytree(folder, fake_root / "gdrive")
        p.check("(Windows) the rclone remote is a copy of the folder, so only the back end side is checked", True)
    launcher = base / ("rclone.cmd" if os.name == "nt" else "rclone")
    if os.name == "nt":
        launcher.write_text(f'@"{PY}" "{HERE / "fake_rclone.py"}" %*\n')
    else:
        launcher.write_text(f'#!/bin/sh\nexec "{PY}" "{HERE / "fake_rclone.py"}" "$@"\n')
        launcher.chmod(launcher.stat().st_mode | stat.S_IEXEC)
    studio.env.update(FAKE_RCLONE_ROOT=str(fake_root), COLLAB_KIT_RCLONE=str(launcher))
    remote_folder = fake_root / "gdrive"
    mach = studio.install("machine", "--cloud-root", "rclone:gdrive:", "--human", "Richard")
    p.check("the back end machine records the folder as an rclone remote", mach.returncode == 0, out(mach))
    cfg = studio.install("backend", "--cloud", "rclone:gdrive:", "--human", "Richard", "--config-only")
    p.check("install.py backend --config-only writes backend.toml", cfg.returncode == 0, out(cfg))
    btoml = studio.home / ".config" / "collab-kit" / "backend.toml"
    if os.name == "nt":
        btoml = studio.home / "AppData" / "Roaming" / "collab-kit" / "backend.toml"
    if not p.check("backend.toml is where the docs say", btoml.is_file(), str(btoml)):
        return p
    text = btoml.read_text(encoding="utf-8")
    text = text.replace("[backend]\n", "[backend]\nlease_settle_seconds = 0\n", 1)
    btoml.write_text(text, encoding="utf-8")
    plan = studio.install("backend", "--cloud", "rclone:gdrive:", "--human", "Richard")
    p.check("without --apply, the schedule is only shown", plan.returncode == 0 and "dry run" in plan.stdout, out(plan))
    p.check("the folder still says no back end before the first pass",
            "No back end runs" in (remote_folder / "00-START-HERE.md").read_text(encoding="utf-8"))
    phone_writes(remote_folder, "_returns/2026-11-23-0700-renew.md",
                 "Project: top\nFrom: Richard\nType: task\nTopic: the passport\n\nChanges v1:\n"
                 "new-item kind=task importance=1 due=2026-12-01 title=\"Renew the passport\"\nEnd.\n")
    run = studio.run(PY, KIT / "engine" / "ck.py", "backend", "run", "--if-waiting")
    p.check("the schedule's minute check (backend run --if-waiting) passes through rclone",
            run.returncode == 0 and "0 problem(s)" in run.stdout, out(run))
    pressing = (remote_folder / "agenda" / "00-PRESSING.md").read_text(encoding="utf-8")
    p.check("the phone's return is filed: the critical item is on the front page", "Renew the passport" in pressing, pressing[:600])
    p.check("the front page says when the back end last ran", "Up to date as of" in pressing, pressing[:300])
    p.check("the start file now tells conversations to file and stop",
            "A back end runs for this folder" in (remote_folder / "00-START-HERE.md").read_text(encoding="utf-8"))
    p.check("the heartbeat a conversation reads exists", (remote_folder / "agenda" / "00-HEARTBEAT.md").is_file())
    if (fake_root / "gdrive").is_symlink():
        brief = laptop.ck(repo, "brief").stdout
        p.check("the laptop's sessions now see a back end running", "Back end: running" in brief, brief[:400])
        ask = laptop.ck(repo, "ask", "Which disk image format?")
        unit = folder / "projects" / "tide-tables" / "collab-kit"
        p.check("with a back end, a session files and does not apply",
                ask.returncode == 0 and not item_files(unit / "agenda") and any(unit.glob("_returns/*.md")), out(ask))
        for f in unit.glob("_returns/*.md"):
            if f.name.lower() != "readme.md":
                t = time.time() - SETTLED
                os.utime(f, (t, t))
        run2 = studio.run(PY, KIT / "engine" / "ck.py", "backend", "run", "--if-waiting")
        p.check("the next pass files the session's question on the project's agenda",
                run2.returncode == 0 and len(item_files(unit / "agenda")) == 1, out(run2))
        doc = laptop.ck(repo, "doctor")
        p.check("ck doctor on the laptop passes", doc.returncode == 0, out(doc))
    return p


PEOPLE = (maya, priya, richard)


def walk(base: Path) -> list[Persona]:
    results = []
    for fn in PEOPLE:
        try:
            results.append(fn(base))
        except Exception as e:                          # noqa: BLE001 (a crash is a failed walk, reported)
            pp = Persona(fn.__name__.capitalize(), "(crashed)")
            pp.check("the walk ran to its end", False, f"{type(e).__name__}: {e}")
            results.append(pp)
    return results


def report(results: list[Persona]) -> str:
    lines = []
    for pp in results:
        n_ok = sum(s.ok for s in pp.steps)
        lines.append(f"\n{pp.name}: {pp.who}\n  {n_ok} of {len(pp.steps)} checks pass")
        for s in pp.steps:
            lines.append(f"  {'ok  ' if s.ok else 'FAIL'}  {s.what}")
            if s.detail:
                lines += [f"        {ln}" for ln in s.detail.splitlines()[-8:]]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    keep = "--keep" in argv
    base = Path(tempfile.mkdtemp(prefix="ck-install-walk-"))
    try:
        results = walk(base)
        print(f"Collab Kit install walk-through ({(KIT / 'VERSION').read_text().strip()})" + report(results))
        if keep:
            print(f"\nThe sandbox is kept: {base}")
        return 0 if all(pp.ok for pp in results) else 1
    finally:
        if not keep:
            shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
