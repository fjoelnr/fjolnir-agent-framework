"""Validate a local handoff for a clean committed Git checkout."""
import json
from pathlib import Path
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf8").strip()


def check(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    head = git("rev-parse", "HEAD")
    base = data["base"]
    if {data["author"], data["reviewer"]} != {"Claude Code", "Codex"}:
        raise ValueError("independent reviewer required")
    if data["head"] != head or git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("stale revision or dirty checkout")
    if len(base) != len(head) or any(c not in "0123456789abcdef" for c in base):
        raise ValueError("full base SHA required")
    git("merge-base", "--is-ancestor", base, head)
    changed = git("diff", "--no-renames", "--name-only", "-z", base, head).rstrip("\0")
    if not changed or sorted(changed.split("\0")) != sorted(data["files"]):
        raise ValueError("unexpected diff")
    if data["test_log"] == data["review_log"]:
        raise ValueError("distinct evidence required")
    for key in ("test_log", "review_log"):
        lines = (path.parent / data[key]).read_text(encoding="utf-8-sig").splitlines()
        if len(lines) < 3 or lines[0] != head or not lines[2 if key == "review_log" else 1].strip():
            raise ValueError("missing or stale evidence")
        if key == "test_log" and lines[-1] != "EXIT 0":
            raise ValueError("test failed")
        if key == "review_log" and (lines[1] != "PASS" or head not in "\n".join(lines[2:])):
            raise ValueError("review open")


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.CalledProcessError) as error:
        sys.exit(f"BLOCKED {error}")
    print("READY for human review")
