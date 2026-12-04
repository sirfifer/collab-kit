"""Imported first by every test module: the tests never read or write this machine's real Collab Kit.

Without it, code under test that reads the machine config (install_project, ck) would find the real
~/.config/collab-kit/config.toml and reach the person's live Collab Kit folder (found 2026-11-19 by a
review: the public example's generator did). A test that needs a config sets its own and, when done,
calls restore() rather than removing the variables.
"""
import atexit
import os
import shutil
import tempfile
import time
from pathlib import Path

_BASE = Path(tempfile.mkdtemp(prefix="ck-tests-"))
atexit.register(shutil.rmtree, _BASE, True)
SAFE = {
    "COLLAB_KIT_CONFIG": str(_BASE / "no-machine-config.toml"),   # never created: no machine config
    "COLLAB_KIT_STATE": str(_BASE / "state"),
    "COLLAB_KIT_DATA": str(_BASE / "data"),
    "XDG_CONFIG_HOME": str(_BASE / "xdg-config"),
    # git reads no machine or user settings: a global `url.….insteadOf` for github.com overrode the
    # tests' stand-in remote on one machine, and 17 tests tried the real GitHub (found 2026-11-25)
    "GIT_CONFIG_GLOBAL": str(_BASE / "gitconfig"),
    "GIT_CONFIG_NOSYSTEM": "1",
}
(_BASE / "gitconfig").write_text("[user]\n\tname = Collab Kit tests\n\temail = tests@example.invalid\n"
                                 "[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n", encoding="utf-8")


# The machine's own rclone and rclone config: a dispatched session inherits them from the dispatcher
# (dispatch.run sets both), and a test read the Studio's real rclone.conf (found 2026-11-26)
UNSET = ("COLLAB_KIT_RCLONE", "COLLAB_KIT_RCLONE_CONFIG")
for _name in UNSET:
    os.environ.pop(_name, None)


def restore() -> None:
    os.environ.update(SAFE)
    os.environ.pop("COLLAB_KIT_RCLONE_CONFIG", None)


restore()


def remove(tmp: tempfile.TemporaryDirectory, seconds: float = 20) -> None:
    """Remove a test's temporary folder. On Windows a process that has just ended (a session's runner,
    a background report) can hold a file or its working folder there a moment longer: try again for
    a few seconds, then fail as before. Never a reason to leave a process running."""
    end = time.monotonic() + seconds
    while True:
        try:
            tmp.cleanup()
            return
        except OSError:
            if time.monotonic() > end:
                raise
            time.sleep(0.2)
