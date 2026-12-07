"""Board: file reservations and worktrees for every open Mission on this machine.

Usage:
  python board.py open <contract.json>       reserve globs, create foundation and Squad worktrees
  python board.py rebase <mission>           move every Squad worktree onto the main branch (after the foundation)
  python board.py collect <mission> <unit>   checkpoint a worktree; print its branch and changed files
                                             (integrate with: git merge --squash <branch>, then commit 3-5 files at a time)
  python board.py close <mission>            release reservations and forget the Mission
  python board.py status                     print the board
  python board.py selftest

State: ~/.claude/elitesquad/active.json (override with ELITESQUAD_HOME). Standard library only.
"""
import fnmatch
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path(os.environ.get("ELITESQUAD_HOME", Path.home() / ".claude" / "elitesquad"))
ACTIVE = HOME / "active.json"
LOCK = HOME / "active.lock"


class Locked:
    """Exclusive lock file; a lock older than 60 s is treated as left by a dead process."""

    def __enter__(self):
        HOME.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL))
                return self
            except FileExistsError:
                if time.time() - LOCK.stat().st_mtime > 60:
                    LOCK.unlink(missing_ok=True)
                time.sleep(0.05)

    def __exit__(self, *exc):
        LOCK.unlink(missing_ok=True)


def load():
    return json.loads(ACTIVE.read_text(encoding="utf-8")) if ACTIVE.exists() else {"missions": {}}


def save(board):
    tmp = ACTIVE.with_suffix(".tmp")
    tmp.write_text(json.dumps(board, indent=2), encoding="utf-8")
    os.replace(tmp, ACTIVE)


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def prefix(glob):
    """Static part of a glob, up to the first wildcard."""
    cut = min([i for i, c in enumerate(glob) if c in "*?["] or [len(glob)])
    return glob[:cut]


def overlaps(a, b):
    # ponytail: prefix test, may report a conflict two exact globs would not have; exact matching if it gets noisy
    pa, pb = prefix(a), prefix(b)
    return pa.startswith(pb) or pb.startswith(pa)


def units(contract):
    """Foundation and every Squad of every Wing as (id, worktree, globs, branch)."""
    m = contract["mission"]
    out = []
    if contract.get("foundation"):
        f = contract["foundation"]
        out.append(("foundation", f["worktree"], f["globs"]))
    for wing in contract.get("wings", []):
        for s in wing["squads"]:
            out.append((s["id"], s["worktree"], s["globs"]))
    return [(uid, wt, globs, f"es/{m}/{uid.lower()}") for uid, wt, globs in out]


def link(src, dst):
    if dst.exists() or not src.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(dst), str(src)], check=True, capture_output=True)
    else:
        os.symlink(src, dst, target_is_directory=True)


def cmd_open(contract_path):
    contract = json.loads(Path(contract_path).read_text(encoding="utf-8"))
    m, repo = contract["mission"], contract["repo"]
    reserved, blocked = [], []
    with Locked():
        board = load()
        held = [(other, g) for other, info in board["missions"].items() if other != m
                for u in info["units"].values() for g in u["globs"]]
        for uid, wt, globs, branch in units(contract):
            hit = [(g, other) for g in globs for other, h in held if overlaps(g, h)]
            if hit:
                blocked += [{"unit": uid, "glob": g, "heldBy": other} for g, other in hit]
                continue
            if not Path(wt).exists():
                git("worktree", "add", "-b", branch, wt, contract.get("mainBranch", "main"), cwd=repo)
            for rel in contract.get("links", []):
                link(Path(repo) / rel, Path(wt) / rel)
            reserved.append({"unit": uid, "worktree": wt, "globs": globs, "branch": branch})
        if reserved:
            board["missions"][m] = {"repo": repo, "contract": str(Path(contract_path).resolve()),
                                    "adr": contract.get("adr", ""), "mainBranch": contract.get("mainBranch", "main"),
                                    "links": contract.get("links", []),
                                    "units": {r["unit"]: r for r in reserved}}
            save(board)
    print(json.dumps({"reserved": [r["unit"] for r in reserved], "blocked": blocked}, indent=2))


def mission(m):
    board = load()
    if m not in board["missions"]:
        sys.exit(f"Mission {m} is not open on the board")
    return board["missions"][m]


def cmd_rebase(m):
    info = mission(m)
    for uid, u in info["units"].items():
        if uid != "foundation":
            git("rebase", info["mainBranch"], cwd=u["worktree"])
    print(f"rebased {len(info['units']) - ('foundation' in info['units'])} worktrees onto {info['mainBranch']}")


def cmd_collect(m, uid):
    info = mission(m)
    u = info["units"][uid]
    wt = u["worktree"]
    git("add", "-A", "--", ".", *[f":!{rel}" for rel in info["links"]], cwd=wt)
    if git("status", "--porcelain", cwd=wt).strip():
        git("commit", "-q", "-m", f"checkpoint: {uid.lower()} collect", cwd=wt)
    files = git("diff", "--name-only", f"{info['mainBranch']}...{u['branch']}", cwd=info["repo"]).split()
    print(json.dumps({"branch": u["branch"], "files": files}, indent=2))
    return u["branch"], files


def cmd_close(m):
    with Locked():
        board = load()
        board["missions"].pop(m, None)
        save(board)
    print(f"closed {m}")


def selftest():
    global HOME, ACTIVE, LOCK
    with tempfile.TemporaryDirectory() as tmp:
        HOME, ACTIVE, LOCK = Path(tmp) / "home", Path(tmp) / "home" / "active.json", Path(tmp) / "home" / "active.lock"
        repo = Path(tmp) / "repo"
        repo.mkdir()
        git("init", "-q", "-b", "main", cwd=repo)
        (repo / "a.txt").write_text("a")
        git("add", "a.txt", cwd=repo)
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init", cwd=repo)

        def contract(name, squad, globs):
            c = {"mission": name, "repo": str(repo), "wings": [{"id": "A", "squads": [
                {"id": squad, "worktree": str(Path(tmp) / f"{name}-{squad}"), "globs": globs}]}]}
            p = Path(tmp) / f"{name}.json"
            p.write_text(json.dumps(c))
            return p

        cmd_open(contract("m1", "S1", ["server/Groups/**"]))
        assert (Path(tmp) / "m1-S1").exists(), "worktree created"
        cmd_open(contract("m2", "S2", ["server/Groups/Rules/**"]))
        assert "m2" not in load()["missions"], "overlapping glob must be blocked"
        cmd_open(contract("m3", "S3", ["web/reports/**"]))
        assert "m3" in load()["missions"], "disjoint glob must be reserved"
        (Path(tmp) / "m1-S1" / "b.txt").write_text("b")
        git("config", "user.name", "t", cwd=repo)
        git("config", "user.email", "t@t", cwd=repo)
        branch, files = cmd_collect("m1", "S1")
        assert files == ["b.txt"], "collect lists the Squad change"
        git("merge", "--squash", branch, cwd=repo)
        git("commit", "-q", "-m", "squad s1", "--", "b.txt", cwd=repo)
        assert (repo / "b.txt").exists(), "squash merge brings the Squad change to main"
        cmd_close("m1")
        assert "m1" not in load()["missions"]
        cmd_open(contract("m2", "S2b", ["server/Groups/Rules/**"]))
        assert "m2" in load()["missions"], "released glob can be reserved again"
        git("worktree", "remove", "--force", str(Path(tmp) / "m1-S1"), cwd=repo)
        git("worktree", "remove", "--force", str(Path(tmp) / "m3-S3"), cwd=repo)
        git("worktree", "remove", "--force", str(Path(tmp) / "m2-S2b"), cwd=repo)
    print("board selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    commands = {"open": cmd_open, "rebase": cmd_rebase, "collect": cmd_collect, "close": cmd_close}
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["status"]:
        print(json.dumps(load(), indent=2))
    elif a and a[0] in commands:
        commands[a[0]](*a[1:])
    else:
        sys.exit(__doc__)
