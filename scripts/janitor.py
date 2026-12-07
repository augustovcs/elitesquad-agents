"""Janitor: remove a Mission's worktrees safely.

Usage:
  python janitor.py <mission> [--delete-branches]
  python janitor.py selftest

For each worktree on the board: unlink the shared folders first (a junction or symlink is removed as a link, its
target is never touched), then `git worktree remove --force`, then `git worktree prune`. Branches stay unless
--delete-branches is given, because they hold the Squad checkpoints. Run it after integration.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import board  # noqa: E402


def unlink(p):
    if os.path.islink(p):
        os.unlink(p)
    elif os.path.isjunction(p):
        os.rmdir(p)  # removes the junction only


def clean(m, delete_branches=False):
    info = board.mission(m)
    repo = info["repo"]
    listed = board.git("worktree", "list", "--porcelain", cwd=repo)
    registered = {os.path.normcase(os.path.abspath(line[9:])) for line in listed.splitlines() if line.startswith("worktree ")}
    failed = []
    for uid, u in info["units"].items():
        wt = Path(u["worktree"])
        for rel in info["links"]:
            unlink(wt / rel)
        if os.path.normcase(os.path.abspath(wt)) in registered:
            r = subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo, capture_output=True, text=True)
            if r.returncode:
                failed.append(f"{uid}: {r.stderr.strip()} (close any shell or editor open inside {wt})")
        elif wt.exists():
            failed.append(f"{uid}: {wt} exists but is not a git worktree; left untouched")
        if delete_branches:
            subprocess.run(["git", "branch", "-D", u["branch"]], cwd=repo, capture_output=True)
    board.git("worktree", "prune", cwd=repo)
    print(f"cleaned {len(info['units']) - len(failed)} of {len(info['units'])} worktrees of {m}")
    for f in failed:
        print("  not cleaned:", f, file=sys.stderr)
    return not failed


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        board.HOME = Path(tmp) / "home"
        board.ACTIVE, board.LOCK = board.HOME / "active.json", board.HOME / "active.lock"
        repo = Path(tmp) / "repo"
        (repo / "web" / "node_modules").mkdir(parents=True)
        (repo / "web" / "node_modules" / "keep.txt").write_text("target must survive")
        board.git("init", "-q", "-b", "main", cwd=repo)
        board.git("config", "user.name", "t", cwd=repo)
        board.git("config", "user.email", "t@t", cwd=repo)
        (repo / "a.txt").write_text("a")
        board.git("add", "a.txt", cwd=repo)
        board.git("commit", "-q", "-m", "init", cwd=repo)
        wt = Path(tmp) / "wt"
        c = {"mission": "m", "repo": str(repo), "links": ["web/node_modules"],
             "wings": [{"id": "A", "squads": [{"id": "S", "worktree": str(wt), "globs": ["x/**"]}]}]}
        (Path(tmp) / "c.json").write_text(json.dumps(c))
        board.cmd_open(str(Path(tmp) / "c.json"))
        assert (wt / "web" / "node_modules" / "keep.txt").exists(), "link created"
        clean("m")
        assert not wt.exists(), "worktree removed"
        assert (repo / "web" / "node_modules" / "keep.txt").exists(), "link target untouched"
    print("janitor selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a:
        sys.exit(0 if clean(a[0], "--delete-branches" in a) else 1)
    else:
        sys.exit(__doc__)
