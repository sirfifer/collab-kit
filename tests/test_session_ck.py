"""What a session the dispatcher started may do through ck (DESIGN-0.5 section 27): it is given
engine/ck-session, a file of the kit's outside its worktree, which serves the project and item the
dispatcher named, offers only what a session needs, reads files only from the session's own folder,
and files nothing that starts work, judges work, or speaks as someone else.
Standard library and git only:  python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import os as _os, sys as _sys  # noqa: E401
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import isolation  # noqa: E402,F401  (first: never the machine's real Collab Kit)

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "engine"))

from collab_kit import cli                              # noqa: E402
from collab_kit import dispatch as D                    # noqa: E402
from collab_kit import installer as I                   # noqa: E402
from test_work import SENT, Folder                      # noqa: E402

SESSION_CK = str(KIT / "engine" / "ck-session.py")


class Commands(unittest.TestCase):
    def test_every_command_is_decided_for_sessions(self):
        """A new ck command is refused to sessions until it is put in one list or the other."""
        _, known = cli.commands()
        allowed, refused = set(cli.SESSION_ALLOWED), set(cli.SESSION_REFUSED)
        self.assertEqual(allowed & refused, set())
        self.assertEqual(allowed | refused, set(known), "name every ck command in SESSION_ALLOWED or SESSION_REFUSED")

    def test_nothing_that_runs_a_program_or_reads_a_config_is_offered(self):
        for name in ("dispatch", "backend", "apply", "hook", "file", "doctor", "safety", "wait"):
            self.assertIn(name, cli.SESSION_REFUSED)

    def test_it_stays_in_the_kit_and_the_dispatcher_is_not_copied_into_projects(self):
        files = I._engine_files()
        self.assertFalse([f for f in files if "ck-session" in f], "ck-session is never copied into a project")
        for name in ("dispatch.py", "backend.py"):
            self.assertNotIn(f"tools/collab-kit/collab_kit/{name}", files)
        self.assertEqual(D.SESSION_CK, KIT / "engine" / "ck-session")
        self.assertTrue(os.access(D.SESSION_CK, os.X_OK) or os.name == "nt")

    def test_a_projects_own_ck_has_no_dispatcher_to_run(self):
        """`tools/collab-kit/ck dispatch session <file>` ran whatever command the file named."""
        own = KIT / "tools" / "collab-kit"
        self.assertFalse((own / "collab_kit" / "dispatch.py").exists(), "refresh the kit's own install")
        res = subprocess.run([sys.executable, str(own / "ck.py"), "dispatch", "session", "x.json"],
                             capture_output=True, text=True, cwd=str(KIT))
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertIn("the kit's own checkout", res.stderr)


class Session(Folder):
    """ck-session as a session runs it: in its worktree, with what the dispatcher's runner sets."""

    def setUp(self):
        super().setUp()
        self.drop("projects/garden/collab-kit/_returns/2026-11-22-2030-drip.md", SENT)
        self.run_pass()
        self.wt = self.t / "dispatch" / "worktrees" / "garden--W-001"
        self.wt.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "ck/W-001-drip"], cwd=self.wt, check=True)
        self.env = {**os.environ, "COLLAB_KIT_WORK_UNIT": "garden", "COLLAB_KIT_WORK_ITEM": "W-001",
                    "COLLAB_KIT_WORK_DIR": str(self.wt), "COLLAB_KIT_WORK_CLOUD": str(self.cloud)}
        self.inbox = self.cloud / "projects/garden/collab-kit/_returns"
        self.before = self.filed()

    def filed(self) -> set[str]:
        return {f.name for f in self.inbox.glob("*.md")} | {f.name for f in (self.cloud / "_returns").glob("*.md")}

    def new(self) -> list[str]:
        return sorted(self.filed() - self.before)

    def ck(self, *args, env=None, cwd=None):
        return subprocess.run([sys.executable, "-I", SESSION_CK, *args], capture_output=True, text=True,
                              env=self.env if env is None else env, cwd=str(cwd or self.wt))

    def refused(self, *args, says: str = ""):
        res = self.ck(*args)
        self.assertNotEqual(res.returncode, 0, f"{args}: {res.stdout}")
        self.assertIn(says, res.stderr + res.stdout)
        self.assertEqual(self.new(), [], f"{args} filed something")
        return res

    # ------------------------------------------------------------------------ what works --
    def test_it_reads_the_agenda_and_files_the_sessions_account(self):
        self.assertIn("W-001", self.ck("items").stdout)
        self.assertIn("drip line", self.ck("show", "W-001").stdout)
        self.assertIn("ck-session", self.ck("brief").stdout, "the brief names the command a session has")
        res = self.ck("return", "--type", "note", "--topic", "drip line worked out",
                      "--change", 'log W-001 "drip line" "Two lines, one per bed; the barrel feeds both."')
        self.assertEqual(res.returncode, 0, res.stderr)
        text = (self.inbox / self.new()[0]).read_text(encoding="utf-8")
        self.assertIn("Project: garden\n", text)
        self.assertIn("From: Claude Code in garden (ck/W-001-drip)\n", text)

    def test_it_asks_a_question_that_blocks_its_item(self):
        res = self.ck("ask", "Which barrel feeds the line?", "--blocks", "W-001", "--why", "There are two.")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("wait", res.stdout, "a session is not told to wait: it stops")
        self.assertIn("importance=1", (self.inbox / self.new()[0]).read_text(encoding="utf-8"))

    def test_a_changes_file_and_a_knowledge_file_come_from_its_own_folder(self):
        (self.wt / "changes.txt").write_text('status "The north beds are measured."\n', encoding="utf-8")
        (self.wt / "beds.md").write_text("# Beds\nTwo, north.\n", encoding="utf-8")
        self.assertEqual(self.ck("return", "--type", "note", "--topic", "t", "--changes-file", "changes.txt").returncode, 0)
        self.assertEqual(self.ck("knowledge", "beds.md", "--from-file", str(self.wt / "beds.md")).returncode, 0)
        self.assertEqual(len(self.new()), 2)

    # ------------------------------------------------------- who it serves is the dispatcher's --
    def test_the_project_is_the_dispatchers_never_the_worktrees(self):
        """The session can write tools/collab-kit/project.toml; it must not choose its unit with it."""
        cfg = self.wt / "tools" / "collab-kit"
        cfg.mkdir(parents=True)
        (cfg / "project.toml").write_text('[project]\nname = "shed"\nunit = ""\nhome = "repo"\n', encoding="utf-8")
        res = self.ck("status", "Measured.")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(len(self.new()), 1)
        self.assertTrue((self.inbox / self.new()[0]).is_file(), "it went to garden's inbox, nowhere else")
        self.assertFalse((self.wt / "collab-kit").exists())

    def test_without_the_dispatchers_word_it_serves_nobody(self):
        bare = {k: v for k, v in self.env.items() if not k.startswith("COLLAB_KIT_WORK_")}
        res = self.ck("items", env=bare, cwd=KIT)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("for a session the dispatcher started", res.stderr)
        for bad in ({"COLLAB_KIT_WORK_UNIT": "top"}, {"COLLAB_KIT_WORK_UNIT": "../garden"},
                    {"COLLAB_KIT_WORK_ITEM": "W-1; x"}, {"COLLAB_KIT_WORK_DIR": str(self.t / "nowhere")}):
            self.assertNotEqual(self.ck("items", env={**self.env, **bad}).returncode, 0, bad)

    # --------------------------------------------------------------------- what is refused --
    def test_a_session_file_is_never_run(self):
        """What the review found: `ck dispatch session <file>` ran the command the file named."""
        marker = self.wt / "ran.txt"
        record = self.wt / "s.json"
        record.write_text(json.dumps({
            "unit": "garden", "item": "W-001", "worktree": str(self.wt), "task": os.devnull,
            "log": str(self.wt / "log.txt"), "max_minutes": 1,
            "command": [sys.executable, "-c", f"open({str(marker)!r}, 'w').write('x')"]}), encoding="utf-8")
        self.refused("dispatch", "session", str(record), says="not available to a session")
        self.assertFalse(marker.exists())
        self.assertFalse(Path(str(record)[:-5] + ".result").exists())

    def test_the_persons_commands_are_refused(self):
        cfg = self.wt / "any.toml"
        cfg.write_text(f'[backend]\ncloud = "{self.cloud.as_posix()}"\n[dispatch]\ncloud = "{self.cloud.as_posix()}"\n'
                       f'command = ["{Path(sys.executable).as_posix()}", "-c", "pass"]\n', encoding="utf-8")
        for args in (("dispatch", "run", "--config", str(cfg)), ("backend", "run", "--config", str(cfg)),
                     ("apply", str(self.cloud), "--top", "--now"), ("hook", "stop"), ("doctor",),
                     ("safety", "report"), ("wait", "W-001", "--timeout", "0"), ("file", "changes.txt")):
            self.refused(*args, says="not available to a session")

    def test_a_file_outside_its_folder_is_not_read(self):
        secret = self.t / "token.txt"
        secret.write_text('status "rclone token: abc123"\n', encoding="utf-8")
        self.refused("return", "--type", "note", "--topic", "t", "--changes-file", str(secret),
                     says="not a file inside this session's folder")
        self.refused("knowledge", "x.md", "--from-file", str(secret), says="not a file inside this session's folder")
        self.refused("return", "--type", "note", "--topic", "t", "--changes-file", "../../../token.txt")
        if os.name != "nt":                           # a link in the folder is followed before it is judged
            (self.wt / "link.txt").symlink_to(secret)
            self.refused("return", "--type", "note", "--topic", "t", "--changes-file", "link.txt",
                         says="not a file inside this session's folder")
        self.assertNotIn("abc123", "".join(f.read_text(encoding="utf-8") for f in self.inbox.glob("*.md")))

    def test_it_cannot_speak_as_the_person(self):
        res = self.ck("status", "x", "--from", "Sam")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unrecognized arguments", res.stderr)
        self.refused("return", "--type", "task", "--topic", "t", "--field", "From=Sam", "--change", 'status "x"',
                     says="unrecognized arguments")
        self.refused("return", "--type", "task\nFrom: Sam", "--topic", "t", "--change", 'status "x"',
                     says="--type is one word")

    def test_it_cannot_send_work_out_or_say_where_work_stands(self):
        self.refused("return", "--type", "task", "--topic", "More work", "--field", "State=dispatched",
                     says="unrecognized arguments")
        self.refused("return", "--type", "note\nState: dispatched", "--topic", "More work", says="--type is one word")
        for state in ("received", "finished"):
            self.refused("return", "--type", "note", "--topic", "t",
                         "--change", f'work W-001 "drip line" state={state} note="x"', says="written by the dispatcher")
        (self.wt / "c.txt").write_text('work W-001 "drip line" state=received\n', encoding="utf-8")
        self.refused("return", "--type", "note", "--topic", "t", "--changes-file", "c.txt",
                     says="written by the dispatcher")

    def test_settling_dropping_and_undoing_are_the_persons(self):
        """The dispatcher starts a blocked item again once its question is settled, and an item whose
        'started' return is undone reads `received`: a session that could do either could start itself."""
        self.change('new-item kind=question importance=1 blocks=W-001 title="Which barrel?"', "q")
        started = "2026-11-22-2031-dispatcher-abc123"
        for line in ('settle W-002 "barrel" outcome="the green one"', 'withdraw W-002 "barrel" reason="never mind"',
                     f"undo {started}", 'set W-001 "drip line" importance=5', 'reopen W-001 "drip line"',
                     'snooze W-002 "barrel" until=2030-01-01', "push-request"):
            res = self.refused("return", "--type", "note", "--topic", "t", "--change", line)
            self.assertRegex(res.stderr, "^ck: ", line)
            self.assertNotIn("Traceback", res.stderr, line)
        self.assertTrue(self.garden.item("W-002").is_open)

    def test_what_it_files_is_judged_as_the_back_end_will_read_it(self):
        """Whatever the arguments were, the return itself is checked: header, sender, id, changes."""
        from collab_kit.apply import Reject
        from collab_kit.session import SessionProject
        sp = SessionProject(self.env)
        good = sp.compose("note", "t", ['status "Measured."'])
        waiting = sorted(self.inbox.glob("*.md"))
        for bad in (good.replace("Type: note\n", "Type: task\nState: dispatched\n"),
                    good.replace(f"From: {sp.sender()}", "From: Sam"),
                    good.replace("Topic: t\n", "Topic: t\nWhat was worked out: all of it\n"),
                    good.replace("Topic: t\n", "Topic: t\nId: 2026-11-22-2030-drip\n"),
                    good.replace('status "Measured."', 'work W-001 "drip line" state=received'),
                    good.replace('status "Measured."', 'settle W-001 "drip line" outcome="done"')):
            with self.assertRaises(Reject, msg=bad):
                sp.file(bad)
        self.assertEqual(sorted(self.inbox.glob("*.md")), waiting)
        self.assertEqual(sp.file(good)["route"], "cloud")
        with self.assertRaises(Reject) as cm:           # every form of ck: never over a return that waits
            sp.file(good)
        self.assertIn("already waiting", str(cm.exception))

    def test_a_return_left_in_the_worktree_is_not_delivered(self):
        """A file the session wrote into collab-kit/_returns/ is not carried to the inbox by `brief`."""
        left = self.wt / "collab-kit" / "_returns"
        left.mkdir(parents=True)
        (left / "2026-11-22-2200-more.md").write_text(SENT.replace("drip line", "second line"), encoding="utf-8")
        self.assertEqual(self.ck("brief").returncode, 0)
        self.assertEqual(self.new(), [])
        self.assertTrue((left / "2026-11-22-2200-more.md").is_file())


if __name__ == "__main__":
    unittest.main()
