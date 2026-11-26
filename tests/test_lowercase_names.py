"""Folder names are lowercase since 2026-11-23 (DESIGN-0.5 section 28): the Collab Kit folder is collab-kit/, the checkpoint folder
wip/. A folder made earlier (named "Collab Kit", with WIP/) keeps working, install.py top renames its
WIP/, and the pages a person or an agent reads never send anyone to the old names."""
import os as _os, sys as _sys  # noqa: E401
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import isolation  # noqa: E402,F401  (first: no test may reach this machine's real Collab Kit)

import re  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
from pathlib import Path  # noqa: E402

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "engine"))

from collab_kit import guided  # noqa: E402
from collab_kit.installer import install_top  # noqa: E402
from collab_kit.store import FolderStore  # noqa: E402
from collab_kit.unit import LEGACY_WIP, WIP, Unit, rename_legacy_wip  # noqa: E402


def names(folder: Path) -> set[str]:
    return {p.name for p in folder.iterdir()}


class NewFolders(unittest.TestCase):
    def test_a_new_folder_is_named_collab_kit_and_has_wip(self):
        self.assertEqual(guided.FOLDER_NAME, "collab-kit")
        self.assertIn("'collab-kit'", guided.preference_line())
        with tempfile.TemporaryDirectory() as t:
            top = Path(t) / "collab-kit"
            install_top(top, human="Sam")
            self.assertIn("wip", names(top))
            self.assertNotIn("WIP", names(top))
            self.assertTrue((top / "wip" / "README.md").is_file())


class OldFolders(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.top = Path(self._t.name) / "Collab Kit"                 # a folder made before the rename
        install_top(self.top, human="Sam")
        (self.top / WIP).rename(self.top / "x")
        (self.top / "x").rename(self.top / LEGACY_WIP)
        (self.top / LEGACY_WIP / "2026-11-20-0900-talk-01.md").write_text("a checkpoint\n")
        self.proj = self.top / "projects" / "garden" / "collab-kit"
        (self.proj / LEGACY_WIP).mkdir(parents=True)
        (self.proj / LEGACY_WIP / "README.md").write_text("# WIP\n")
        (self.proj / "00-START-HERE.md").write_text("# garden\n")

    def tearDown(self):
        self._t.cleanup()

    def test_notes_in_an_old_wip_folder_are_still_read(self):
        notes = Unit(FolderStore(self.top), "top", home="cloud", top=True).wip_notes()
        self.assertEqual([e.name for e in notes], ["2026-11-20-0900-talk-01.md"])

    def test_install_top_renames_every_wip_folder_and_keeps_the_notes(self):
        plan = install_top(self.top, human="Sam")
        self.assertIn("wip", names(self.top))
        self.assertNotIn(LEGACY_WIP, names(self.top))
        self.assertTrue((self.top / "wip" / "2026-11-20-0900-talk-01.md").is_file())
        self.assertIn("wip", names(self.proj))
        self.assertNotIn(LEGACY_WIP, names(self.proj))
        self.assertNotIn("_wip-renaming", names(self.top))
        self.assertIsNotNone(plan)

    def test_a_dry_run_only_says_it_would_rename(self):
        install_top(self.top, human="Sam", dry=True)
        self.assertIn(LEGACY_WIP, names(self.top))

    def test_renaming_twice_does_nothing_the_second_time(self):
        fs = FolderStore(self.top)
        self.assertEqual(rename_legacy_wip(fs), "renamed")
        self.assertEqual(rename_legacy_wip(fs), "")


# The pages that tell people and agents where things are. History (CHANGELOG entries, applied returns,
# the snapshot of the kit's own folder) keeps the names it had.
PAGES = ["README.md", "AGENTS.md", "CLAUDE.md", "DESIGN-0.5.md", "CONTRIBUTING.md", ".github", "docs", "templates",
         ".claude/skills", "install.py", "engine/collab_kit"]
OLD = re.compile(r"\bWIP/|Collab Kit/|My Drive/Collab Kit|folder '?Collab Kit'")
ALLOWED = re.compile(r"threads in WIP/: 1|has WIP/ where|still named WIP/|unit.s WIP/ to|\{where\}WIP/|WIP/: notes in both|it was `(?:WIP|Collab Kit)/`|named `WIP/`|renames? `WIP/`|`WIP/` to `wip/`|beside a `WIP/`")


class Pages(unittest.TestCase):
    def test_no_page_sends_anyone_to_an_old_name(self):
        bad = []
        for rel in PAGES:
            p = KIT / rel
            files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()
                                              and f.suffix in (".md", ".py", ".svg", ".toml", ".txt", ".yml")]
            for f in files:
                if "__pycache__" in f.parts:
                    continue
                for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                    if OLD.search(line) and not ALLOWED.search(line):
                        bad.append(f"{f.relative_to(KIT)}:{n}: {line.strip()[:120]}")
        self.assertEqual(bad, [], "old folder names on a page:\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
