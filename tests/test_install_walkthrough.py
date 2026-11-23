"""The install walk-through (tests/install_walkthrough.py) as a unit test, so CI runs it on every
system: three newcomers install the kit for real, and every result they are promised holds
(docs/install-walkthrough.md)."""
import isolation  # noqa: F401  (first: no test may reach this machine's real Collab Kit)

import shutil
import tempfile
import unittest
from pathlib import Path

import install_walkthrough as walk


class InstallWalkthrough(unittest.TestCase):
    def test_three_newcomers_get_what_they_were_promised(self):
        base = Path(tempfile.mkdtemp(prefix="ck-install-walk-"))
        self.addCleanup(shutil.rmtree, base, True)
        results = walk.walk(base)
        failed = [pp for pp in results if not pp.ok]
        self.assertFalse(failed, walk.report(failed))
        self.assertEqual([pp.name for pp in results], ["Maya", "Priya", "Richard"])


if __name__ == "__main__":
    unittest.main()
