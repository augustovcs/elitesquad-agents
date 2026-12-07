"""Guard: PreToolUse hook that keeps subagents inside their Mission Contract.

Rules, only while a Mission is open on the board (scripts/board.py) and only for subagents (input has agent_id):
  1. Read-only classes (overwatch, red-cell, infiltrator, extractor, pathfinder outside the ADR folder) never edit code.
  2. A file inside a Squad or foundation worktree must match that unit's globs (or the Mission's map file).
  3. The main checkout of a repository with an open Mission is the Conductor's only.
The main session is never blocked. Exit 2 blocks and the stderr text is the reason the agent sees.
`python guard.py selftest` runs the checks.
"""
import fnmatch
import json
import os
import sys
import tempfile
from pathlib import Path

HOME = Path(os.environ.get("ELITESQUAD_HOME", Path.home() / ".claude" / "elitesquad"))
READ_ONLY = {"overwatch", "red-cell", "infiltrator", "extractor"}


def norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/")


def inside(path, root, shown):
    """Compare case-insensitively on Windows, report the path as the agent wrote it."""
    root = norm(root).rstrip("/") + "/"
    return path.startswith(root), shown[len(root):]


def verdict(event, active):
    """Return None to allow, or the reason to block."""
    if not event.get("agent_id"):
        return None
    tin = event.get("tool_input") or {}
    target = tin.get("file_path") or tin.get("notebook_path")
    if not target:
        return None
    shown = os.path.abspath(os.path.join(event.get("cwd") or ".", target)).replace("\\", "/")
    path = norm(shown)
    if path.startswith(norm(HOME).rstrip("/") + "/"):
        return None
    cls = (event.get("agent_type") or "").split(":")[-1]
    for m, info in active.get("missions", {}).items():
        adr = info.get("adr", "").strip("/")
        if cls in READ_ONLY:
            return f"{cls} is read-only in Mission {m}: report the change, the owner Operator makes it."
        for uid, u in info["units"].items():
            hit, rel = inside(path, u["worktree"], shown)
            if hit:
                if any(fnmatch.fnmatch(rel.lower(), g.lower()) for g in u["globs"]):
                    return None
                if adr and fnmatch.fnmatch(rel.lower(), f"{adr}/map-adr*.md".lower()):
                    return None
                return (f"{rel} is outside unit {uid} of Mission {m} (globs: {', '.join(u['globs'])}). "
                        "Report it as a followup; the Conductor moves it to the right Squad or to the foundation.")
        hit, rel = inside(path, info["repo"], shown)
        if hit:
            if cls == "pathfinder" and adr and rel.lower().startswith(adr.lower() + "/"):
                return None
            return (f"The main checkout of {info['repo']} belongs to the Conductor while Mission {m} is open. "
                    "Work only in your worktree.")
    return None


def main():
    event = json.load(sys.stdin)
    active_file = HOME / "active.json"
    if not active_file.exists():
        return 0
    reason = verdict(event, json.loads(active_file.read_text(encoding="utf-8")))
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


def selftest():
    tmp = tempfile.gettempdir()
    repo, wt = f"{tmp}/repo", f"{tmp}/wt-groups"
    active = {"missions": {"m": {"repo": repo, "adr": "docs/adr/078-x", "units": {
        "GROUPS": {"worktree": wt, "globs": ["server/Groups/**", "web/groups/**"]}}}}}

    def ev(path, agent="a1", cls="elitesquad-agents:operator"):
        return {"agent_id": agent, "agent_type": cls, "cwd": tmp, "tool_input": {"file_path": path}}

    assert verdict(ev(f"{wt}/server/Groups/Group.cs"), active) is None, "own glob allowed"
    assert "server/Program.cs" in verdict(ev(f"{wt}/server/Program.cs"), active), "outside glob blocked, path shown as written"
    assert verdict(ev(f"{wt}/docs/adr/078-x/map-adr078.md"), active) is None, "map allowed"
    assert verdict(ev(f"{repo}/server/Groups/Group.cs"), active), "main checkout blocked"
    assert verdict(ev(f"{repo}/server/x.cs", agent=None), active) is None, "Conductor never blocked"
    assert verdict(ev(f"{wt}/server/Groups/G.cs", cls="elitesquad-agents:overwatch"), active), "reviewer read-only"
    assert verdict(ev(f"{repo}/docs/adr/078-x/adr-078.md", cls="elitesquad-agents:pathfinder"), active) is None
    assert verdict(ev(f"{tmp}/elsewhere/file.txt"), active) is None, "outside any Mission allowed"
    print("guard selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
    else:
        sys.exit(main())
