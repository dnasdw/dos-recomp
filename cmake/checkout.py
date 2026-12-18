"""Populate a staged checkout without requiring the Git command-line tools."""

import sys
import tempfile
from pathlib import Path

import pygit2


def clone(url, branch, revision, dest):
    repo = pygit2.clone_repository(url, dest, checkout_branch=branch)
    try:
        pin = pygit2.Oid(hex=revision)
        if repo.head.target != pin:
            if not repo.descendant_of(repo.head.target, pin):
                raise SystemExit(f"{revision} is not on origin/{branch}")
            # Only the newly cloned staging directory can reach this reset.
            repo.reset(pin, pygit2.enums.ResetMode.HARD)
    finally:
        repo.free()


def checkout(url, branch, revision, dest):
    # The dependency project holds bootstrap.lock throughout the clone.
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        stage = Path(temp) / "pcrecomp"
        clone(url, branch, revision, stage)
        if dest.exists() or dest.is_symlink():
            raise SystemExit(f"Refusing to replace {dest}")
        stage.rename(dest)


if __name__ == "__main__":
    checkout(*sys.argv[1:4], Path(sys.argv[4]))
