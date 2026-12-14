#!/usr/bin/env python3
"""ck-session: ck for a session the dispatcher started (see collab_kit/cli.py, SESSION_ALLOWED).

Run from the kit's own checkout by its full path, never copied into a project: what makes it safe to
allow is that the session cannot change it. Which project, item and folder it serves come from the
dispatcher's runner (the environment), never from its arguments or from a file in the worktree.
"""
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Collab Kit needs Python 3.11 or later")
sys.path.insert(0, str(Path(__file__).resolve().parent))    # the kit's engine only, never the folder it runs in
sys.dont_write_bytecode = True

from collab_kit.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(session=True))
