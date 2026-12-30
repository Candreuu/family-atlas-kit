"""The workspace: plain files that any person or program can read.

family.json          people and how they connect
records/*.json       what one document says, kept apart from what you conclude
questions.json       what is still unknown
log/*.jsonl          searches, passes and requests, one line each, only ever added to
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
TIERS = ["Record", "Probable", "Family", "Lead", "Hint"]
SEEN = ["image", "transcript", "index", "tree", "memory"]
LIFESPAN = 110      # born longer ago than this: treated as dead
PARENT_AGE = 12     # a parent is at least this much older than a child
RECENT_DEATH = 10   # a death this recent is shared as a year only

MONTHS = {m: i + 1 for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split())}


class KitError(Exception):
    """Something the person can fix. The message says how."""


def today() -> dt.date:
    fixed = os.environ.get("ATLAS_TODAY")
    return dt.date.fromisoformat(fixed) if fixed else dt.date.today()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def parse_date(value) -> dict:
    """Read a date as written. Returns year, month, day, and whether it is exact."""
    out = {"year": None, "month": None, "day": None, "exact": False, "text": str(value or "")}
    s = str(value or "").strip()
    if not s:
        return out
    m = re.search(r"\b(\d{4})-(\d{2})(?:-(\d{2}))?\b", s)
    if m:
        out.update(year=int(m[1]), month=int(m[2]), day=int(m[3]) if m[3] else None)
    else:
        word = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
        m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{word},?\s+(\d{{4}})\b", s, re.I)
        n = re.search(rf"\b{word}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", s, re.I)
        o = re.search(rf"\b{word}\s+(\d{{4}})\b", s, re.I)
        if m:
            out.update(day=int(m[1]), month=MONTHS[m[2].lower()], year=int(m[3]))
        elif n:
            out.update(day=int(n[2]), month=MONTHS[n[1].lower()], year=int(n[3]))
        elif o:
            out.update(month=MONTHS[o[1].lower()], year=int(o[2]))
        else:
            y = re.search(r"\b(\d{4})\b", s)
            if y:
                out["year"] = int(y[1])
    vague = re.search(r"\b(about|abt|circa|ca|c|est|cal|before|bef|after|aft|between|bet|from|or)\b|[?~]", s, re.I)
    out["exact"] = bool(out["day"] and not vague)
    out["vague"] = bool(vague)
    return out


def year(value) -> int | None:
    return parse_date(value)["year"]


def iso(value) -> str | None:
    """YYYY-MM-DD for an exact date, else None."""
    d = parse_date(value)
    return f"{d['year']:04d}-{d['month']:02d}-{d['day']:02d}" if d["exact"] else None


def _read(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise KitError(f"{path} is not valid JSON (line {e.lineno}): {e.msg}") from e


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


class Workspace:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        if not (self.root / "family.json").exists():
            raise KitError(f"No family.json in {self.root}. Start one with: atlas.py init FOLDER")
        self.family = _read(self.root / "family.json", {})
        people = self.family.get("people", {})
        if isinstance(people, list):
            people = {str(p["id"]): p for p in people}
        self.people: dict[str, dict] = {}
        for pid, p in people.items():
            p = dict(p, id=str(pid))
            p["parents"] = [str(x) for x in p.get("parents", [])]
            p["spouses"] = [dict(s, id=str(s["id"])) if isinstance(s, dict) else {"id": str(s)}
                            for s in p.get("spouses", [])]
            self.people[str(pid)] = p
        self.records = [_read(f, {}) for f in sorted((self.root / "records").glob("*.json"))]
        ids = [r.get("id") for r in self.records]
        for r in self.records:
            if not r.get("id"):
                raise KitError("Every file in records/ needs an id.")
        doubled = {i for i in ids if ids.count(i) > 1}
        if doubled:
            raise KitError(f"Record ids used twice: {', '.join(sorted(doubled))}")
        self.questions = _read(self.root / "questions.json", [])

    # people -------------------------------------------------------------
    def person(self, pid) -> dict:
        pid = str(pid)
        if pid in self.people:
            return self.people[pid]
        raise KitError(f"No person with id {pid}. Find ids with: atlas.py people")

    def children(self, pid):
        return [p for p in self.people.values() if pid in p["parents"]]

    def siblings(self, pid):
        mine = set(self.person(pid)["parents"])
        return [p for p in self.people.values() if p["id"] != pid and mine & set(p["parents"])]

    def latest_birth(self, pid, _seen=()):
        """The latest year this person can have been born, or None."""
        p = self.person(pid)
        d = parse_date(p.get("born"))
        if d["year"]:
            return d["year"] + (10 if d.get("vague") else 0)
        if pid in _seen:
            return None
        kids = [self.latest_birth(c["id"], (*_seen, pid)) for c in self.children(pid)]
        kids = [k for k in kids if k]
        return min(kids) - PARENT_AGE if kids else None

    def is_living(self, pid) -> bool:
        """Unknown counts as living. A wrong 'living' costs a line; a wrong 'dead' exposes someone."""
        p = self.person(pid)
        if p.get("died") or p.get("buried") or p.get("living") is False:
            return False
        born = self.latest_birth(pid)
        return not (born and today().year - born > LIFESPAN)

    def generation(self, start=None) -> dict[str, int]:
        """Distance up the tree from the starting person."""
        start = str(start or self.family.get("root") or "")
        if start not in self.people:
            return {}
        seen, queue = {start: 0}, [start]
        for pid in queue:
            for par in self.people[pid]["parents"]:
                if par in self.people and par not in seen:
                    seen[par] = seen[pid] + 1
                    queue.append(par)
        return seen

    def save_family(self):
        self.family["people"] = self.people
        _write(self.root / "family.json", self.family)

    def save_questions(self):
        _write(self.root / "questions.json", self.questions)

    # logs ---------------------------------------------------------------
    def log(self, name) -> list[dict]:
        path = self.root / "log" / f"{name}.jsonl"
        if not path.exists():
            return []
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def append(self, name, entry) -> dict:
        path = self.root / "log" / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"id": f"{name[0]}{len(self.log(name)) + 1}", "at": now(), **entry}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry


def init(folder, title="Our family") -> Path:
    root = Path(folder).expanduser().resolve()
    if root == KIT or KIT in root.parents:
        raise KitError("Keep your family outside the kit's own folder, so it can never be pushed "
                       "with the kit. Try a folder beside it, such as ../my-family")
    if (root / "family.json").exists():
        raise KitError(f"{root} already holds a family.json. Nothing was changed.")
    for d in ("records", "log", "originals", "media", "reports"):
        (root / d).mkdir(parents=True, exist_ok=True)
    _write(root / "family.json", {"version": 1, "title": title, "root": None, "people": {}})
    _write(root / "questions.json", [])
    for src, dst in (("workspace-agents.md", "AGENTS.md"), ("workspace-gitignore", ".gitignore")):
        if not (root / dst).exists():
            (root / dst).write_text((KIT / "templates" / src).read_text(encoding="utf-8").replace("{kit}", str(KIT)), encoding="utf-8")
    if not (root / "CLAUDE.md").exists():
        (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    return root
