"""Prepare the pinned checkout without requiring the Git command-line tools."""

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


def update(repo, branch, pin):
    head = repo.head
    if head.target == pin:
        return
    if repo.state() or repo.status():
        raise SystemExit(f"Cannot switch {repo.workdir} to {pin}: local changes or a Git "
                         "operation in progress. Save your work or move the checkout aside.")

    tracking = f"refs/remotes/origin/{branch}"

    def on_branch(commit):
        tip = repo.references.get(tracking)
        if tip is None or commit not in repo:
            return False
        return tip.target == commit or repo.descendant_of(tip.target, commit)

    if not on_branch(pin):
        print(f"Fetching origin/{branch} for pcrecomp {pin}", flush=True)
        repo.remotes["origin"].fetch([f"+refs/heads/{branch}:{tracking}"])
        if not on_branch(pin):
            raise SystemExit(f"{pin} is not on origin/{branch}")
        if repo.head.name != head.name or repo.head.target != head.target or repo.state() or repo.status():
            raise SystemExit(f"Checkout changed during fetch: {repo.workdir}. Retry the build.")
    if not on_branch(head.target):
        raise SystemExit(f"Cannot switch {repo.workdir}: HEAD has commits outside "
                         f"origin/{branch}. Preserve your work and move the checkout aside.")

    print(f"Switching pcrecomp from {head.target} to {pin}", flush=True)
    strategy = pygit2.enums.CheckoutStrategy
    repo.checkout_tree(repo[pin], strategy=strategy.SAFE | strategy.DONT_OVERWRITE_IGNORED)
    if head.name == f"refs/heads/{branch}":
        head.set_target(pin, "Update to the DOS Ports pin")
    else:
        repo.set_head(pin)  # Leave any other local branch pointing at its original commit.


def checkout(url, branch, revision, dest):
    # The dependency project holds bootstrap.lock throughout the clone or update.
    if dest.exists() or dest.is_symlink():
        git = dest / ".git"
        if not git.is_dir() or git.resolve() != dest.parent.resolve() / dest.name / ".git":
            raise SystemExit(f"Refusing to replace {dest}: expected a local Git checkout")
        repo = pygit2.Repository(dest, flags=pygit2.enums.RepositoryOpenFlag.NO_SEARCH)
        try:
            if not repo.workdir or Path(repo.workdir).resolve() != dest.resolve():
                raise SystemExit(f"Unexpected Git working directory for {dest}")
            update(repo, branch, pygit2.Oid(hex=revision))
        finally:
            repo.free()
        return

    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        stage = Path(temp) / "pcrecomp"
        clone(url, branch, revision, stage)
        if dest.exists() or dest.is_symlink():
            raise SystemExit(f"Refusing to replace {dest}")
        stage.rename(dest)


if __name__ == "__main__":
    try:
        checkout(*sys.argv[1:4], Path(sys.argv[4]))
    except (pygit2.GitError, KeyError, OSError) as exc:
        raise SystemExit(f"Could not prepare pcrecomp at {sys.argv[4]}: {exc}") from None
