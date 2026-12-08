"""Cost: how many agents a Contract spawns and what they cost just to start. Shown in the approval question.

Usage:
  python cost.py <contract.json> [start_tokens]   start_tokens = measured start cost of one agent (default 43000)
  python cost.py selftest

Counts the flow of workflows/mission.js: per Squad its Operators, one Overwatch, one Red Cell (assumed: at least one
high finding), one Breacher when it has a backend Operator, one fix Operator; per Wing with 2+ Squads one cross-squad
Overwatch and one fix; per Mission one Pathfinder, the Sappers and one Infiltrator when the Contract has live UI paths.
Work tokens come on top and depend on the task; this is the floor.
"""
import json
import sys
from pathlib import Path


def agents(contract):
    squads = [s for w in contract.get("wings", []) for s in w["squads"]]
    count = {"pathfinder": 1, "sapper": len((contract.get("foundation") or {}).get("sappers") or [1])}
    count["operator"] = sum(len(s["operators"]) + 1 for s in squads)  # builders + one fix per Squad
    count["overwatch"] = len(squads)
    count["red-cell"] = len(squads)
    count["breacher"] = sum(any(o["kind"] == "backend" for o in s["operators"]) for s in squads)
    multi = sum(len(w["squads"]) > 1 for w in contract.get("wings", []))
    count["overwatch"] += multi
    count["operator"] += multi
    count["infiltrator"] = int(any(s.get("liveUi") for s in squads))
    return count


def report(contract, start=43000):
    c = agents(contract)
    total = sum(c.values())
    return {"agents": c, "total": total, "startTokens": total * start}


def selftest():
    sq = lambda i, *k: {"id": i, "operators": [{"kind": x} for x in k], "liveUi": ["/x"]}
    c = {"wings": [{"id": "A", "squads": [sq("S1", "backend", "frontend"), sq("S2", "frontend")]}]}
    r = report(c, 1000)
    # pathfinder 1, sapper 1, operators 3 + 2 fix + 1 cross fix, overwatch 2 + 1 cross, red-cell 2, breacher 1, infiltrator 1
    assert r["total"] == 15 and r["startTokens"] == 15000, r
    print("cost selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a:
        print(json.dumps(report(json.loads(Path(a[0]).read_text(encoding="utf-8")), int(a[1]) if a[1:] else 43000), indent=2))
    else:
        sys.exit(__doc__)
