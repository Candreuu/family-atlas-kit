"""Make a copy that is safe to pass on, and check any folder before it leaves the machine."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .gedcom import dump
from .model import RECENT_DEATH, KitError, Workspace, _write, parse_date, today
from .names import key, plain, split

MONTH = "January February March April May June July August September October November December".split()
PATTERNS = {
    "email address": re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b"),
    "phone number": re.compile(r"(?<![\d./-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?![\d-])"),
    "U.S. social security number": re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])"),
    "home folder path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)[A-Za-z0-9._-]+"),
    "secret key": re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[bap]-[\w-]{10,})"
                             r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
SAFE_EMAIL = re.compile(r"@(?:example\.(?:com|org|net)|users\.noreply\.github\.com)$|^noreply@", re.I)
TEXT = {".md", ".txt", ".json", ".jsonl", ".csv", ".html", ".js", ".css", ".py", ".ged", ".yml", ".yaml", ".toml", ".svg", ".xml", ".sh", ".mjs", ".ts", ".tsx", ""}
SKIP = {".git", "node_modules", "__pycache__"}


def public_people(ws: Workspace) -> dict[str, dict]:
    """Living and unknown: only 'Living relative' and the links. A death in the last ten years: years only."""
    out = {}
    for pid, p in ws.people.items():
        if ws.is_living(pid):
            out[pid] = {"id": pid, "name": "Living relative", "parents": p["parents"],
                        "spouses": [{"id": s["id"]} for s in p["spouses"]]}
            continue
        q = {k: p[k] for k in ("id", "name", "name_marked", "sex", "born", "birthplace", "died", "deathplace", "parents", "tier", "culture") if p.get(k)}
        q.setdefault("parents", [])
        d = parse_date(p.get("died"))
        recent = d["year"] and today().year - d["year"] <= RECENT_DEATH
        if recent or p.get("protect"):
            for f in ("born", "died"):
                y = parse_date(q.get(f))["year"]
                if y:
                    q[f] = str(y)
        q["spouses"] = [{"id": s["id"]} if s["id"] in ws.people and ws.is_living(s["id"]) else
                        {k: v for k, v in s.items() if k in ("id", "married", "place")} for s in p["spouses"]]
        out[pid] = q
    return out


def make(ws: Workspace, folder) -> dict:
    out = Path(folder).expanduser().resolve()
    if out.exists() and any(out.iterdir()):
        raise KitError(f"{out} is not empty. Choose a new folder.")
    people = public_people(ws)
    _write(out / "family.json", {"version": 1, "title": ws.family.get("title", ""), "root": ws.family.get("root"), "people": people})
    (out / "family.ged").write_text(dump(people), encoding="utf-8")
    hidden = sum(p["name"] == "Living relative" for p in people.values())
    return {"folder": str(out), "people": len(people), "hidden": hidden, "check": check(ws, out),
            "note": "Notes, records, searches and pictures are not in this copy."}


def _dates(value) -> list[str]:
    d = parse_date(value)
    if not d["exact"]:
        return []
    y, m, n = d["year"], d["month"], d["day"]
    mo = MONTH[m - 1]
    return [f"{y}-{m:02d}-{n:02d}", f"{n} {mo} {y}", f"{n} {mo[:3]} {y}", f"{mo} {n}, {y}", f"{mo[:3]} {n}, {y}", f"{m}/{n}/{y}", f"{m:02d}/{n:02d}/{y}"]


def protected(ws: Workspace | None) -> list[dict]:
    out = []
    if not ws:
        return out
    for pid, p in ws.people.items():
        living = ws.is_living(pid)
        d = parse_date(p.get("died"))["year"]
        recent = bool(d and today().year - d <= RECENT_DEATH)
        if not (living or recent or p.get("protect")):
            continue
        names = []
        if living:
            for n in [p["name"], *p.get("aliases", [])]:
                s = split(n, p.get("culture", ""))
                if s["given"] and s["surnames"]:
                    names += [(key(s["given"][0]), key(x.split()[-1])) for x in s["surnames"]]
        out.append({"id": pid, "names": names, "dates": _dates(p.get("born")) + ([] if living else _dates(p.get("died")))})
    return out


def check(ws: Workspace | None, target, terms: list[str] | None = None) -> dict:
    """Look for living people, protected dates, contact details, keys, local paths and your own words."""
    target = Path(target).expanduser().resolve()
    if not target.exists():
        raise KitError(f"{target} does not exist.")
    files = [target] if target.is_file() else sorted(f for f in target.rglob("*") if f.is_file() and not SKIP & set(f.relative_to(target).parts))
    guard, found, unread = protected(ws), [], []
    terms = [plain(t).lower().strip() for t in terms or [] if t.strip()]
    # one pattern for all words: a long list compiled word by word takes minutes
    private = re.compile("|".join(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])" for t in sorted(set(terms), key=len, reverse=True))) if terms else None
    for f in files:
        name = str(f.relative_to(target)) if target.is_dir() else f.name
        if f.suffix.lower() not in TEXT:
            unread.append(name)
        for t in terms:
            if t in plain(name).lower():
                found.append({"file": name, "line": 0, "what": "your private word in the file name"})
        if f.suffix.lower() not in TEXT:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            unread.append(name)
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for what, pat in PATTERNS.items():
                for m in pat.finditer(line):
                    if what == "email address" and SAFE_EMAIL.search(m[0]):
                        continue
                    found.append({"file": name, "line": i, "what": what})
            low = plain(line).lower()
            for _ in private.finditer(low) if private else ():
                found.append({"file": name, "line": i, "what": "your private word"})
            if not guard:
                continue
            words = re.findall(r"[a-z]+", low.replace("'", ""))
            where: dict[str, list[int]] = {}
            for n, w in enumerate(words):
                where.setdefault(w, []).append(n)
            for g in guard:
                if any(a in where and b in where and any(0 < abs(x - y) <= 4 for x in where[a] for y in where[b]) for a, b in g["names"]):
                    found.append({"file": name, "line": i, "what": f"name of a living person (id {g['id']})"})
                if any(d in line for d in g["dates"]):
                    found.append({"file": name, "line": i, "what": f"protected full date (id {g['id']})"})
    return {"clean": not found, "files_read": len(files) - len(set(unread)), "found": found[:200], "total": len(found),
            "not_read": sorted(set(unread)),
            "limits": "Pictures, audio, PDFs and nicknames are not checked. Look at those yourself."}
