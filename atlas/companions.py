"""Fetch other people's projects at the exact commit that was looked at. Nothing of theirs is run."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .model import KIT, KitError


def listing() -> list[dict]:
    return json.loads((KIT / "knowledge" / "companions.json").read_text(encoding="utf-8"))["companions"]


def fetch(cid: str, folder) -> dict:
    c = next((x for x in listing() if x["id"] == cid), None)
    if not c:
        raise KitError(f"No companion {cid}. See: atlas.py companions")
    dest = Path(folder).expanduser().resolve() / c["repo"].split("/")[1]
    if dest.exists():
        raise KitError(f"{dest} exists already. Nothing was changed.")
    dest.mkdir(parents=True)

    def git(*a):
        r = subprocess.run(["git", "-C", str(dest), *a], capture_output=True, text=True)
        if r.returncode:
            raise KitError(f"git {a[0]}: {r.stderr.strip()[:300]}")
        return r.stdout.strip()
    git("init", "-q")
    git("remote", "add", "origin", f"https://github.com/{c['repo']}.git")
    git("fetch", "-q", "--depth", "1", "origin", c["commit"])
    git("checkout", "-q", "--detach", "FETCH_HEAD")
    if git("rev-parse", "HEAD") != c["commit"]:
        raise KitError("The commit that arrived is not the pinned one.")
    return {"folder": str(dest), "commit": c["commit"], "license": c["license"], "use": c.get("use", "Read its README."),
            "note": "Nothing was run. Read the project first."}
