#!/usr/bin/env python3
"""Which keys run out soon, from the list of key names in the plans repo. It never sees a key itself.

    .team/run.cmd keys.py

The list is keys.md in the owner's private plans repo. How to keep it is in .team/keys.md.
"""
import base64
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
from cleanup import git  # noqa: E402

COLUMNS = ["Key", "Used by", "Saved in", "Runs out", "How to replace it"]
NAME = re.compile(r"[^\s|][^|]* - [^|]+ - [^|]+")  # App - Service - What it is
SOON = 14  # days


def read(text):
    """(key name, app, date or None, what's wrong or '') for each row."""
    for line in text.splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if not line.strip().startswith("|") or cells == COLUMNS or set("".join(cells)) <= set(":- "):
            continue
        wrong = "" if len(cells) == len(COLUMNS) else f"needs {len(COLUMNS)} cells"
        if not wrong and not NAME.fullmatch(cells[0]):
            wrong = "should be named like 'App - Service - What it is'"
        ends = None
        if not wrong and cells[3].casefold() != "never":
            try:
                ends = date.fromisoformat(cells[3])
            except ValueError:
                wrong = "needs a date like 2027-01-31, or 'never', under Runs out"
        yield cells[0], cells[1] if len(cells) > 1 else "", ends, wrong


def soon(text, today):
    for name, app, ends, wrong in read(text):
        if wrong:
            yield f"KEY LIST: {name} {wrong}"
        elif ends and (ends - today).days <= SOON:
            days = (ends - today).days
            when = f"ran out on {ends}" if days < 0 else "runs out today" if not days else f"runs out in {days} days, on {ends}"
            yield f"KEY: {name} ({app}) {when}. Tell the owner, with the steps from the key list"


def fetch(root):
    """The key list, or None if it can't be read."""
    import board  # it needs this file first
    try:
        run = subprocess.run(["gh", "api", f"repos/{board.plans(root)}/contents/keys.md"], cwd=root, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=30)
        return base64.b64decode(json.loads(run.stdout)["content"]).decode("utf-8") if run.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, SystemExit):
        return None


def warnings(root):
    """For the end of the board: only what needs doing."""
    text = fetch(root)
    return list(soon(text, date.today())) if text else []


def main():
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("Run this inside the app's folder.")
    text = fetch(Path(top))
    if text is None:
        sys.exit("Couldn't read keys.md in the plans repo. Is it there, and are you signed in to GitHub?")
    print("\n".join(soon(text, date.today())) or f"No key runs out in the next {SOON} days.")


if __name__ == "__main__":
    main()
