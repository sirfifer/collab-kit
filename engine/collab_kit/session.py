"""The project side: what an agent working in a repository uses to see and change Collab Kit.

A repository with Collab Kit installed has tools/collab-kit/ (this engine, vendored; the `ck`
launcher; project.toml). From there this module finds the project's unit (its folder in the Collab
Kit folder, or the repository's own collab-kit/), whether a back end is running, and files returns
the way the start files describe: one format, one inbox, one writer per file.

Where a return goes (DESIGN-0.5 sections 5, 7, 16):
  - a back end is running and the folder is reachable:  the unit's cloud inbox; the back end applies it.
  - a back end is set up but late or stopped:           the same inbox, never applied here (it waits for
                                                        the back end, which holds the lease); the brief
                                                        says so.
  - no back end was ever set up, home is the cloud folder (level 1): the cloud inbox, applied there at once; two
                                                        sessions that took the same item number heal
                                                        (the later file renumbers itself).
  - home is the repository, no back end reachable:      the repository's collab-kit/_returns/, never
                                                        applied here (sessions never mint item
                                                        numbers in a repository); the back end
                                                        applies it once it reaches the main branch.
  - home is the cloud folder but it is unreachable:     the repository's collab-kit/_returns/, to be
                                                        committed; the next session that can reach the
                                                        folder delivers it.
"""
from __future__ import annotations

import atexit
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import tempfile
from pathlib import Path

from . import config as C
from . import kit_version
from . import returns as R
from .apply import Planner, Reject, apply_return, heal_duplicates
from .store import FolderStore, RcloneStore, Store, StoreError, SubStore, open_store
from .text import check_project_name, fold, slug, utcnow
from .unit import AGENDA, RETURNS, Unit
from .views import HEARTBEAT_PAGE, STALE_MINUTES, read_heartbeat

REPO_UNIT_DIR = "collab-kit"
HEARTBEAT = "_backend/heartbeat.json"
VENDORED_ROOT = Path(__file__).resolve().parents[3]    # <repo>, when this file is <repo>/tools/collab-kit/collab_kit/


def git(root: Path, *args: str, timeout: float = 8) -> str | None:
    try:
        res = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout if res.returncode == 0 else None


def parse_time(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


RCLONE_CACHE = "rclone-cache"                           # in the machine's state folder: file contents by md5


def open_cloud(machine: dict) -> Store | None:
    """The Collab Kit folder as this machine's config names it, if it is set up and there. Through
    rclone it is read from one listing taken now (a `ck` command is short): a file is downloaded only
    when its md5 is not in the machine's cache (DESIGN-0.5 section 22), so a brief takes seconds."""
    cloud = machine.get("cloud", {})
    spec = C.expand(cloud.get("root", ""))
    for key, env in (("rclone", "COLLAB_KIT_RCLONE"), ("rclone_config", "COLLAB_KIT_RCLONE_CONFIG")):
        if cloud.get(key) and not os.environ.get(env):
            os.environ[env] = C.expand(cloud[key])   # a machine that reaches the folder through rclone
    if not spec:
        return None
    try:
        store = open_store(spec)
        if isinstance(store, FolderStore) and not store.root.is_dir():
            return None
        if isinstance(store, RcloneStore):
            store.snapshot(C.state_dir() / RCLONE_CACHE)
            atexit.register(store.end_snapshot)
        return store if store.list("") else None
    except (StoreError, OSError):
        return None


def backend_state(c: Store | None, human: str = "the owner") -> dict:
    """What the folder's heartbeat says about its back end. `configured`: a back end has run for this
    folder, so sessions file returns and never apply them (they wait for it and its lease). A heartbeat
    that cannot be read just now counts as configured: when unsure, file, never apply."""
    if not c:
        return {"known": False, "live": False, "configured": False,
                "say": "unknown (the Collab Kit folder is not reachable from here)"}
    try:
        raw = c.read(HEARTBEAT)
    except (StoreError, OSError) as e:
        return {"known": False, "live": False, "configured": True,
                "say": f"unknown: its heartbeat cannot be read just now ({str(e)[:80]}); returns are filed, not applied"}
    if not raw:
        return {"known": True, "live": False, "configured": False, "say": "none is running"}
    try:
        hb = json.loads(raw)
        last = parse_time(hb["last_run"])
        every = int(hb.get("interval_minutes", 60))
        age_min = (utcnow() - last).total_seconds() / 60
    except (ValueError, KeyError, TypeError):
        return {"known": True, "live": False, "configured": True, "stopped": True,
                "say": "its heartbeat file is unreadable"}
    live = age_min <= max(3 * every, 90)            # routing: file only while it is keeping up
    stopped = age_min > max(3 * every, 24 * 60)        # said loudly only after a day
    when = last.strftime("%Y-%m-%d %H:%M UTC")
    problems = hb.get("problems") or []
    # The minute check's own heartbeat (agenda/00-HEARTBEAT.md), where the back end keeps one: silent
    # for more than ten minutes means it is down now, long before a full pass is overdue. A back end
    # from before that file existed has none, and nothing is said.
    checked, quiet, quiet_min = None, False, 0
    try:
        checked = read_heartbeat(c.read(HEARTBEAT_PAGE))
    except (StoreError, OSError):
        checked = None
    if checked:
        quiet_min = int((utcnow() - max(checked, last)).total_seconds() // 60)
        quiet = quiet_min > STALE_MINUTES
    if live and quiet:
        say = (f"not checking: its last check of the inboxes was {max(checked, last).strftime('%Y-%m-%d %H:%M UTC')}, "
               f"{quiet_min} minutes ago, and it checks every minute, so it is down or cannot reach the folder")
    else:
        say = (f"running (it checks the inboxes every minute; last full pass {when}, at least one every {every} minutes)"
               if live else f"stopped: its last full pass was {when}" if stopped else
               f"late: its last full pass was {when}, and one is due at least every {every} minutes")
    if problems and isinstance(problems, list):
        say += f"; {len(problems)} problem(s) listed at the top of agenda/00-PRESSING.md"
    if not live or quiet:
        say += f"; returns wait in the inbox until it runs again: tell {human}"
    accepts = [str(x) for x in hb.get("accepts", [])] if isinstance(hb.get("accepts"), list) else []
    return {"known": True, "live": live, "configured": True, "stopped": stopped, "say": say, "last": when,
            "quiet": quiet, "quiet_minutes": quiet_min, "accepts": accepts,
            "checked": checked.strftime("%Y-%m-%d %H:%M UTC") if checked else ""}


class Project:
    def __init__(self, root: Path, machine: dict | None = None):
        self.root = root
        self.cfg = C.project(root)
        self.machine = machine if machine is not None else C.machine()
        p = self.cfg["project"]
        self.name: str = p["name"]
        self.home: str = p["home"]
        self.unit_rel: str = p["unit"]
        self._cloud: Store | None | bool = False
        self._backend: dict | None = None

    @classmethod
    def find(cls, start: Path | str | None = None) -> "Project | None":
        """The project at or above `start` (default: the current folder); else the one named by
        $CLAUDE_PROJECT_DIR; else the project this engine is vendored in (so `ck` works from any
        folder, e.g. a session started in ~/dev).
        One exception: a vendored `ck` called by its full path from inside ANOTHER project answers for
        its own project, not the folder's (an agent checking project A from project B's folder was told
        about B). A worktree of the same project is the same project: the folder's checkout wins."""
        vendored = VENDORED_ROOT if (VENDORED_ROOT / C.PROJECT_FILE).is_file() else None
        for cand in (start or os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR")):
            if cand:
                root = C.find_project_root(Path(cand))
                if root:
                    if (start is None and vendored is not None and root.resolve() != vendored.resolve()
                            and C.project(root)["project"]["name"] != C.project(vendored)["project"]["name"]):
                        return cls(vendored)
                    return cls(root)
        if vendored is not None:
            return cls(vendored)
        return None

    def ck(self, cwd: str | Path | None = None) -> str:
        """How to call ck from `cwd`: short inside the project, absolute anywhere else."""
        try:
            inside = Path(cwd or os.getcwd()).resolve().is_relative_to(self.root.resolve())
        except OSError:
            inside = False
        launcher = self.root / "tools" / "collab-kit" / "ck"
        return "tools/collab-kit/ck" if inside else f'"{launcher.as_posix()}"'

    # ------------------------------------------------------------------------- stores --
    def cloud(self) -> Store | None:
        """The Collab Kit folder, if this machine is set up to reach it and it is there."""
        if self._cloud is False:
            self._cloud = open_cloud(self.machine)
        return self._cloud or None

    def cloud_unit(self) -> Unit | None:
        c = self.cloud()
        if not c:
            return None
        try:
            sub = SubStore(c, self.unit_rel)
            return Unit(sub, self.name, home=self.home) if sub.list("") else None
        except StoreError:
            return None

    def repo_unit(self) -> Unit:
        return Unit(FolderStore(self.root / REPO_UNIT_DIR), self.name, home="repo")

    def top_unit(self) -> Unit | None:
        c = self.cloud()
        return Unit(c, "top", home="cloud", top=True) if c else None

    def view(self) -> tuple[Unit | None, str]:
        """The copy of the unit to read. Home in the cloud: the cloud folder. Home in the repository:
        the cloud copy only while a back end keeps it current, else this checkout's collab-kit/."""
        repo_dir = self.root / REPO_UNIT_DIR
        if self.home == "repo":
            cu = self.cloud_unit()
            if cu and self.backend()["live"]:
                return cu, "the Collab Kit folder (the back end's copy of this repository's collab-kit/)"
            if repo_dir.is_dir():
                return self.repo_unit(), "this checkout's collab-kit/ (the project's home)"
            return cu, "the Collab Kit folder"
        cu = self.cloud_unit()
        if cu:
            return cu, "the Collab Kit folder (the project's home)"
        if self.folder_missing():
            return None, (f"nowhere: the Collab Kit folder is reachable, but it has no folder for this project "
                          f"({self.unit_rel})")
        return None, "nowhere: the Collab Kit folder is not reachable from this machine"

    def folder_missing(self) -> bool:
        """True when the Collab Kit folder can be read and this project has no folder in it. That is
        never normal for a project whose home is the folder: the project was renamed or moved, or
        its folder was never made. (A repository-homed project has a copy there only while a back
        end serves it.) An unreachable folder is a different thing: returns wait and are delivered."""
        return self.home == "cloud" and bool(self.cloud()) and self.cloud_unit() is None

    # ---------------------------------------------------------------------- back end --
    def backend(self) -> dict:
        if self._backend is None:
            self._backend = backend_state(self.cloud(), self.machine.get("human") or "the owner")
        return self._backend

    # ------------------------------------------------------------------------ kit version --
    def kit_status(self) -> dict:
        here = kit_version()
        src = C.expand(self.machine.get("kit", {}).get("source", ""))
        newest = None
        if src:
            v = Path(src) / "VERSION"
            if v.is_file():
                newest = v.read_text(encoding="utf-8").strip()
        behind = bool(newest) and vkey(newest) > vkey(here)
        return {"here": here, "newest": newest, "behind": behind, "source": src}

    # ------------------------------------------------------------------------- filing --
    def sender(self) -> str:
        branch = (git(self.root, "branch", "--show-current") or "").strip()
        return f"Claude Code in {self.name}" + (f" ({branch})" if branch else "")

    def route(self) -> tuple[str, Unit, bool, str]:
        """(where, unit to file into, apply now?, how it is checked: 'full' or 'grammar')."""
        be = self.backend()
        cu = self.cloud_unit()
        if cu and be["live"]:
            return "cloud", cu, False, "full"
        if self.home == "cloud" and cu:            # applied here only where no back end was ever set up:
            return "cloud", cu, not be.get("configured"), "full"   # a late one gets its inbox, and its lease
        if self.home == "repo":
            return "repo", self.repo_unit(), False, "full" if (self.root / REPO_UNIT_DIR / "agenda").is_dir() else "grammar"
        return "offline", self.repo_unit(), False, "grammar"

    def file(self, text: str, *, dry_run: bool = False) -> dict:
        """Validate a return, put it where it belongs, and apply it when nobody else will."""
        rid = f"{utcnow().strftime('%Y-%m-%d-%H%M')}-{secrets.token_hex(2)}"
        ret = R.parse(text, rid + ".md")
        if fold(ret.project) != fold(self.name):
            raise Reject(f"this return says Project: {ret.project[:60]}, but this repository is '{self.name}'")
        if not ret.complete:
            raise Reject("the return does not end with 'End.'")
        where, target, now, check = self.route()
        if check == "full":
            try:
                Planner(self.view()[0] or target, ret, self.top_unit()).plan()
            except Reject as e:
                raise Reject(f"not filed: {e}") from None
        name = f"{ret.id}.md"
        if target.store.exists(f"{RETURNS}/{name}"):  # a filed return is never changed, by an id given twice either
            raise Reject(f"a return with the id {ret.id} is already waiting in the inbox: file what is new, "
                         "under an id of its own")
        result = {"id": ret.id, "route": where, "applied": False, "minted": [], "file": None, "renumbered": []}
        if dry_run:
            result["dry_run"] = True
            return result
        target.store.mkdir(RETURNS)
        target.store.write(f"{RETURNS}/{name}", text)
        result["file"] = f"{RETURNS}/{name}"
        if now:
            out = apply_return(target, ret, name, top=self.top_unit())
            result.update(applied=out.status in ("applied", "recorded", "undone"), minted=out.minted,
                          status=out.status, message=out.message)
            if out.minted:
                target.store.refresh(AGENDA)          # another conversation's item may have landed since the listing
                result["renumbered"] = heal_duplicates(target)
            if result["applied"]:
                try:                                    # level 1: nobody else keeps the agenda's front page
                    from .views import rebuild_without_backend
                    rebuild_without_backend(self.cloud(), self.machine.get("human") or "the owner", utcnow().date())
                except Exception:                       # noqa: BLE001 (the change itself is filed and applied)
                    pass
        log_filed(self.root, self.name, ret.id, where)
        return result

    def compose(self, rtype: str, topic: str, changes: list[str], **fields) -> str:
        rid = f"{utcnow().strftime('%Y-%m-%d-%H%M')}-{slug(topic, 32)}-{secrets.token_hex(2)}"
        return R.render_return(self.name, rid, fields.pop("sender", None) or self.sender(), rtype, topic,
                               changes, **fields)

    def deliver_offline(self) -> list[str]:
        """Returns filed while the Collab Kit folder was unreachable (cloud-homed projects) are moved
        into the cloud inbox as soon as it is reachable. The removal from collab-kit/_returns/ is a
        change to commit."""
        if self.home != "cloud":
            return []
        inbox = self.root / REPO_UNIT_DIR / RETURNS
        cu = self.cloud_unit()
        if not inbox.is_dir() or not cu:
            return []
        moved = []
        for p in sorted(inbox.glob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            dest = f"{RETURNS}/{p.name}"
            if not cu.store.exists(dest):
                cu.store.write(dest, p.read_text(encoding="utf-8"))
            p.unlink()
            moved.append(p.name)
        return moved


SESSION_LAUNCHER = Path(__file__).resolve().parents[1] / "ck-session"      # <kit>/engine/ck-session
WORK_ENV = ("COLLAB_KIT_WORK_UNIT", "COLLAB_KIT_WORK_ITEM", "COLLAB_KIT_WORK_DIR")


class NotASession(Exception):
    """`ck-session` was run by something other than a session the dispatcher started."""


class SessionProject(Project):
    """The project as a session the dispatcher started sees it (DESIGN-0.5 section 27, "What a
    session may do through ck"). Which project, which item, which folder and which Collab Kit folder
    come from the dispatcher (the environment its runner sets), never from a file in the worktree:
    the session can change every file there, `tools/collab-kit/project.toml` included.

    What it files is checked as the back end will read it (the parsed return, not the arguments it
    was built from): it has the five header lines this class wrote and no other, so it speaks as
    this session and sends no work out; and its changes are the ones in SESSION_OPS, a session's own
    account, questions, status and knowledge. Settling, dropping, undoing, and saying where work
    stands are the person's and the dispatcher's: a session that settled the question it is blocked
    on, or undid the return that started it, would be starting its own work again."""

    SESSION_OPS = ("log", "status", "knowledge", "new-item")
    HEADER = {"project", "id", "from", "type", "topic"}

    def __init__(self, env=None):
        env = os.environ if env is None else env
        name, item, folder = (str(env.get(k, "") or "") for k in WORK_ENV)
        if not (name and item and folder):
            raise NotASession("ck-session is for a session the dispatcher started (it sets "
                              + ", ".join(WORK_ENV) + "); in a repository, use tools/collab-kit/ck")
        if name == "top":
            raise NotASession("top-level work has no ck: say what you did in your commit messages")
        why = check_project_name(name)
        if why or not R.item_id(item):
            raise NotASession(f"the dispatcher named no usable project and item ({why or item[:40]})")
        self.root = Path(folder).resolve()
        if not self.root.is_dir():
            raise NotASession(f"the session's folder is not there: {self.root}")
        self.item = R.item_id(item)
        self.cfg = {"project": {"name": name, "unit": f"projects/{name}/collab-kit", "home": "cloud"},
                    "session": {"stop_check": False}}
        self.machine = C.machine()
        if env.get("COLLAB_KIT_WORK_CLOUD"):          # the folder the dispatcher itself reads
            self.machine["cloud"] = {**self.machine["cloud"], "root": env["COLLAB_KIT_WORK_CLOUD"]}
        self.name, self.home, self.unit_rel = name, "cloud", self.cfg["project"]["unit"]
        self._cloud = False
        self._backend = None
        self._composed: set[str] = set()

    def ck(self, cwd=None) -> str:
        return f'"{SESSION_LAUNCHER.as_posix()}"'

    def inside(self, path: str) -> Path:
        """A file the session names (`--changes-file`, `--from-file`), which must be in its own
        folder once every link is followed: `ck` is not a way to read the rest of the machine."""
        try:
            p = Path(path)
            p = (p if p.is_absolute() else Path.cwd() / p).resolve(strict=True)
        except (OSError, RuntimeError):
            raise Reject(f"no file {path[:200]}") from None
        if not (p.is_file() and p.is_relative_to(self.root)):
            raise Reject(f"{path[:200]} is not a file inside this session's folder ({self.root}): "
                         "write it there, then name it")
        return p

    def compose(self, rtype: str, topic: str, changes: list[str], **fields) -> str:
        fields.pop("sender", None)                    # a session speaks as itself, whatever it was told
        if any(fields.values()):
            raise Reject("a session's return has no extra header lines (--field): say it in a `log` line")
        if not re.fullmatch(r"[a-z][a-z-]{0,19}", rtype or ""):
            raise Reject(f"--type is one word (note, question, decision, status), not {rtype[:40]!r}")
        text = super().compose(rtype, topic, changes)
        try:
            self._composed.add(R.parse(text).id)
        except R.ReturnError as e:                    # a change line that does not parse: said, as `file` says it
            raise Reject(str(e)) from None
        return text

    def file(self, text: str, *, dry_run: bool = False) -> dict:
        ret = R.parse(text, "session.md")
        if "state" in ret.fields:
            raise Reject("a session the dispatcher started sends no work out (a State line): put what "
                         "should be done next in your account, or ask")
        if ret.fields.get("from", "") != self.sender():
            raise Reject(f"a session files as itself ({self.sender()}), never as someone else")
        if set(ret.fields) != self.HEADER or ret.id not in self._composed:
            raise Reject("a session's return has the header ck-session writes, and nothing else")
        for ch in ret.changes:
            if ch.op == "work":
                raise Reject("where work stands (a `work` line) is written by the dispatcher, from what it "
                             "checked: say what you did with `log`")
            if ch.op not in self.SESSION_OPS:
                raise Reject(f"line {ch.line}: a session the dispatcher started files {', '.join(self.SESSION_OPS)}; "
                             f"`{ch.op}` is the person's to say. Put it in your account (`log`), or ask")
        return super().file(text, dry_run=dry_run)

    def deliver_offline(self) -> list[str]:
        return []                                     # files found in the worktree are never delivered unread


def vkey(v: str) -> tuple:
    """Version order: 0.5.0-rc1 < 0.5.0 < 0.5.1."""
    core, _, pre = v.strip().partition("-")
    nums = []
    for part in core.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return (*nums, 0 if pre else 1, pre)


# -------------------------------------------------------------- per-session markers --

def _session_dir() -> Path:
    d = C.state_dir() / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def log_filed(root: Path, project: str, rid: str, route: str) -> None:
    d = C.state_dir()
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "filed.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"root": str(root.resolve()), "project": project, "id": rid, "route": route,
                            "at": utcnow().isoformat()}) + "\n")


def filed_since(root: Path, since: str) -> list[dict]:
    """Returns filed from this checkout (this worktree, not just this project) since `since`."""
    p = C.state_dir() / "filed.jsonl"
    if not p.is_file():
        return []
    want = str(root.resolve())
    out = []
    for line in p.read_text(encoding="utf-8").splitlines()[-1000:]:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("root") == want and e.get("at", "") >= since:
            out.append(e)
    return out


def safe_session_id(sid: str) -> str:
    return "".join(ch for ch in str(sid) if ch.isalnum() or ch in "-_")[:80] or "unknown"


def load_session(sid: str) -> dict:
    p = _session_dir() / f"{safe_session_id(sid)}.json"
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {"repos": {}}
    except (OSError, ValueError):
        return {"repos": {}}


def save_session(sid: str, state: dict) -> None:
    d = _session_dir()
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, d / f"{safe_session_id(sid)}.json")


def claim_once(sid: str, what: str) -> bool:
    """True the first time this session claims `what` (atomic across parallel hooks)."""
    p = _session_dir() / f"{safe_session_id(sid)}.{safe_session_id(what)}"
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return True
    except FileExistsError:
        return False


def _fingerprint(root: Path, rel: str) -> str:
    try:
        st = (root / rel).stat()
        return f"{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        return "gone"


def snapshot(root: Path, exclude: set[str] | None = None) -> dict:
    """Where the checkout stands: HEAD, and each uncommitted file with a fingerprint (so a further
    change to a file that was already modified still counts)."""
    head = (git(root, "rev-parse", "HEAD") or "").strip()
    status = git(root, "status", "--porcelain=v1", "--untracked-files=all") or ""
    dirty = {p: _fingerprint(root, p) for p in sorted(_paths(status) - (exclude or set()))}
    return {"head": head, "dirty": dirty, "at": utcnow().isoformat()}


def _paths(porcelain: str) -> set[str]:
    out = set()
    for line in porcelain.splitlines():
        if len(line) > 3:
            path = line[3:]
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            out.add(path.strip('"'))
    return out


IGNORED_FOR_RECORD = ("collab-kit/", "tools/collab-kit/", ".claude/")


def changed_since(root: Path, snap: dict) -> tuple[list[str], list[str]]:
    """(project files changed since the snapshot, collab-kit files changed since it). Commits count
    only along the first parent and without merges, so a pull or a merge of someone else's work is
    not counted as this session's."""
    before = snap.get("dirty", {})
    if isinstance(before, list):                    # an older state file
        before = {p: "" for p in before}
    now = _paths(git(root, "status", "--porcelain=v1", "--untracked-files=all") or "")
    files = {p for p in now if p not in before or (before[p] and before[p] != _fingerprint(root, p))}
    head = (git(root, "rev-parse", "HEAD") or "").strip()
    if snap.get("head") and head and head != snap["head"]:
        # commits made since the snapshot (a pull of older work from elsewhere is not this session's)
        log = git(root, "log", "--first-parent", "--no-merges", f"--since={snap.get('at', '')}", "--format=",
                  "--name-only", f"{snap['head']}..{head}") or ""
        files |= {x for x in log.splitlines() if x}
    project = sorted(f for f in files if not f.startswith(IGNORED_FOR_RECORD))
    kit = sorted(f for f in files if f.startswith("collab-kit/"))
    return project, kit
