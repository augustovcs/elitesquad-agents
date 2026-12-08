"""Machine-wide queues with N slots (BuildQueue = "build" with 2, Infiltrator = "chrome" with 1).

Usage:
  python slots.py run <name> <slots> -- <command ...>   wait for a slot, run, free the slot (exit code passes through);
                                                        prints "ok" or only the failing lines, full log on disk
  python slots.py acquire <name> <slots> [ttl_seconds]  wait for a slot, print a token (for work outside one command)
  python slots.py release <name> <token>
  python slots.py selftest

`run` holds an OS file lock, freed even if the process dies. `acquire` writes a token file that expires after ttl
(default 1800 s) so a crashed agent never blocks the queue forever. Standard library only.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HOME = Path(os.environ.get("ELITESQUAD_HOME", Path.home() / ".claude" / "elitesquad")) / "queues"

if os.name == "nt":
    import msvcrt

    def try_lock(f):
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False
else:
    import fcntl

    def try_lock(f):
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False


def slot_dir(name):
    d = HOME / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def token_alive(slot, ttl):
    tok = slot.with_suffix(".token")
    return tok.exists() and time.time() - tok.stat().st_mtime < ttl


def hold(name, slots, ttl=1800):
    """Block until a slot is free; return its locked file handle."""
    d = slot_dir(name)
    while True:
        for i in range(int(slots)):
            slot = d / f"slot-{i}.lock"
            f = open(slot, "a+")
            if try_lock(f) and not token_alive(slot, ttl):
                return f, slot
            f.close()
        time.sleep(0.5)


def brief(out, limit=40):
    """Lines that name an error or failure (first `limit`), else the last `limit` lines."""
    lines = out.splitlines()
    hits = [ln for ln in lines if any(w in ln.lower() for w in ("error", "fail", "exception"))]
    return "\n".join(hits[:limit] or lines[-limit:])


def run(name, slots, cmd):
    """Green prints "ok", red prints the failing lines; the full output goes to a log file, never to the agent."""
    f, _ = hold(name, slots)
    try:
        r = subprocess.run(cmd, shell=len(cmd) == 1, capture_output=True, text=True, errors="replace")
    finally:
        f.close()
    out = (r.stdout or "") + (r.stderr or "")
    log = slot_dir(name) / f"last-{os.getpid()}.log"
    log.write_text(out, encoding="utf-8")
    print("ok" if r.returncode == 0 else f"{brief(out)}\n(exit {r.returncode}; full log: {log})")
    return r.returncode


def acquire(name, slots, ttl=1800):
    f, slot = hold(name, slots, int(ttl))
    tok = slot.with_suffix(".token")
    tok.write_text(str(os.getpid()))
    f.close()
    return slot.stem


def release(name, token):
    (slot_dir(name) / f"{token}.token").unlink(missing_ok=True)


def selftest():
    global HOME
    with tempfile.TemporaryDirectory() as tmp:
        HOME = Path(tmp)
        live, peak, lock = [0], [0], threading.Lock()

        def job():
            f, _ = hold("build", 2)
            with lock:
                live[0] += 1
                peak[0] = max(peak[0], live[0])
            time.sleep(0.6)
            with lock:
                live[0] -= 1
            f.close()

        threads = [threading.Thread(target=job) for _ in range(5)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert peak[0] == 2, f"expected at most 2 at once, saw {peak[0]}"
        t1 = acquire("chrome", 1, 60)
        got = []
        waiter = threading.Thread(target=lambda: got.append(acquire("chrome", 1, 60)))
        waiter.start()
        time.sleep(0.8)
        assert not got, "second Infiltrator must wait"
        release("chrome", t1)
        waiter.join(5)
        assert got, "released slot must be taken"
        release("chrome", got[0])
        noisy = "\n".join(f"line {i}" for i in range(500)) + "\nerror CS1002: ; expected\n"
        assert brief(noisy) == "error CS1002: ; expected", "red output keeps only the failing line"
        assert brief("a\nb\nc", 2) == "b\nc", "no error word: tail"
    print("queue selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["run"] and "--" in a:
        sys.exit(run(a[1], a[2], a[a.index("--") + 1:]))
    elif a[:1] == ["acquire"]:
        print(acquire(*a[1:]))
    elif a[:1] == ["release"]:
        release(a[1], a[2])
    else:
        sys.exit(__doc__)
