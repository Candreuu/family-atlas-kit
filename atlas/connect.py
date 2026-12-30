"""Test what you already hold against what you still do not know.

The answer is often in the folder: a sister's certificate names the parents, and nobody asks whether the
open question belongs to that family. This compares every record with every other and with every open
question. It counts facts beyond the name. It never says that two people are the same.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .model import Workspace, iso, parse_date, year
from .names import key, match, plain, split, surname_match

HEADS = {"head", "father", "mother", "parent", "wife", "husband"}
CHILD = {"child", "son", "daughter", "bride", "groom", "deceased", "applicant", "baptized", "subject", "infant"}
STREET = {"street": "st", "avenue": "ave", "av": "ave", "road": "rd", "place": "pl", "boulevard": "blvd", "lane": "ln",
          "drive": "dr", "court": "ct", "terrace": "ter", "east": "e", "west": "w", "north": "n", "south": "s"}


def address_key(a: str) -> str | None:
    words = re.findall(r"[a-z0-9]+", plain(a).lower())
    if len(words) < 2 or not words[0][0].isdigit():
        return None
    return " ".join(STREET.get(w, w) for w in words[:4])


def mention_birth(m: dict, r: dict) -> int | None:
    if m.get("born"):
        return year(m["born"])
    y = year(r.get("date"))
    return y - int(m["age"]) if y and str(m.get("age", "")).isdigit() else None


def dates_of(r: dict) -> dict[str, str]:
    out = {}
    if iso(r.get("date")):
        out[iso(r["date"])] = f"date of {r.get('kind') or 'record'}"
    for d in r.get("dates", []):
        d = d if isinstance(d, dict) else {"date": d}
        if iso(d.get("date")):
            out[iso(d["date"])] = d.get("what", "date in the record")
    for m in r.get("people", []):
        for f in ("born", "died", "married"):
            if iso(m.get(f)):
                out[iso(m[f])] = f"{m['name']}, {f}"
    return out


class Index:
    def __init__(self, ws: Workspace):
        self.ws = ws
        self.surnames = Counter()
        for r in ws.records:
            for s in {key(x) for m in r.get("people", []) for x in split(m["name"], m.get("culture", ""))["surnames"]}:
                self.surnames[s] += 1
        self.n = max(1, len(ws.records))
        self._forms, self._like, self._dates = {}, {}, {}

    def rarity(self, name: str) -> float:
        s = split(name)["surnames"]
        c = self.surnames.get(key(s[-1]), 1) if s else self.n
        return 1 + math.log(self.n / max(1, c)) / math.log(self.n + 1)

    def forms(self, m: dict) -> list[str]:
        """The name as written, and for a known person also the aliases and married names."""
        k = (m["name"], str(m.get("person")))
        if k not in self._forms:
            self._forms[k] = self._all_forms(m)
        return self._forms[k]

    def _all_forms(self, m: dict) -> list[str]:
        out = [m["name"]]
        p = self.ws.people.get(str(m.get("person")))
        if p:
            out += [p["name"], *p.get("aliases", [])]
            first = split(p["name"], p.get("culture", ""))["given"][:1]
            for s in p["spouses"]:
                q = self.ws.people.get(s["id"])
                sur = split(q["name"], q.get("culture", ""))["surnames"] if q else []
                if first and sur and p.get("sex") != "M":
                    out.append(f"{first[0]} {sur[0]}")
        return list(dict.fromkeys(out))

    def like(self, m: dict, q: dict) -> float:
        c = m.get("culture", "") or q.get("culture", "")
        k = (m["name"], str(m.get("person")), q["name"], str(q.get("person")), c)
        if k not in self._like:
            self._like[k] = max(match(x, y, c) for x in self.forms(m) for y in self.forms(q))
        return self._like[k]

    def dates(self, r: dict) -> dict[str, str]:
        if r["id"] not in self._dates:
            self._dates[r["id"]] = dates_of(r)
        return self._dates[r["id"]]

    def shared(self, a: dict, b: dict) -> dict:
        facts, score, names = [], 0.0, []
        for m in a.get("people", []):
            for q in b.get("people", []):
                s = self.like(m, q)
                if s < 0.6:
                    continue
                x, y = mention_birth(m, a), mention_birth(q, b)
                if x and y and abs(x - y) > 5:
                    continue
                linked = bool(m.get("person")) and str(m.get("person")) == str(q.get("person"))
                if m.get("person") and q.get("person") and not linked:
                    continue
                names.append({"a": m["name"], "b": q["name"], "match": s, "linked": linked,
                              "roles": [m.get("role", ""), q.get("role", "")],
                              "ages_agree": bool(x and y)})
        best = {}
        for n in sorted(names, key=lambda n: -n["match"]):
            if n["a"] not in {v["a"] for v in best.values()}:
                best.setdefault(n["b"], n)
        names = list(best.values())
        for n in names:
            score += n["match"] * self.rarity(n["a"])
            if n["ages_agree"]:
                facts.append(f"ages of {n['a']} and {n['b']} agree")
                score += 1
        if len(names) >= 2:
            facts.append(f"{len(names)} people in common: " + ", ".join(n["a"] for n in names))
            score += 2 * (len(names) - 1)
        da, db = self.dates(a), self.dates(b)
        for d in set(da) & set(db):
            facts.append(f"same date {d}: {da[d]} / {db[d]}")
            score += 3
        for d in da:
            for e in db:
                if d != e and d[5:] == e[5:]:
                    facts.append(f"same day of the year, {abs(int(d[:4]) - int(e[:4]))} years apart: {d} / {e} (may be chance)")
                    score += 0.5
        for x in {address_key(q) for q in a.get("addresses", [])} & {address_key(q) for q in b.get("addresses", [])} - {None}:
            facts.append(f"same address: {x}")
            score += 3
        if a.get("place") and plain(a["place"]).lower() == plain(b.get("place", "")).lower():
            score += 0.3
        return {"names": names, "facts": facts, "score": round(score, 2)}


def pairs(ws: Workspace, record: str | None = None, limit: int = 15) -> list[dict]:
    """Records worth reading side by side. Pairs already joined through the same people are left out."""
    ix, out = Index(ws), []
    rs = ws.records
    if record and record not in {r["id"] for r in rs}:
        raise_missing(record)
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if record and record not in (a["id"], b["id"]):
                continue
            if a["id"] == b.get("copy_of") or b["id"] == a.get("copy_of"):
                continue    # a transcript and its source are one piece of evidence
            s = ix.shared(a, b)
            fresh = [n for n in s["names"] if not n["linked"]]
            solid = [f for f in s["facts"] if "may be chance" not in f]
            # three shared people are more than one fact, but the first of them is the name itself
            weight = len(solid) + max(0, len(s["names"]) - 2)
            if not solid or (not fresh and not any("same address" in f for f in solid)):
                continue
            out.append({"a": a["id"], "b": b["id"], "a_title": a.get("title", ""), "b_title": b.get("title", ""), "seen": [a.get("seen", ""), b.get("seen", "")], **s,
                        "verdict": verdict(weight, a, b)})
    return sorted(out, key=lambda x: -x["score"])[:limit]


def raise_missing(rid):
    from .model import KitError
    raise KitError(f"No record with id {rid}. List them with: atlas.py records")


def verdict(n: int, *records) -> str:
    weak = [r["id"] for r in records if r.get("seen") in ("tree", "memory")]
    if weak:
        return f"a pointer only: {', '.join(weak)} is a tree or a memory. Find the record behind it"
    return ("name only: not evidence" if n == 0 else "one fact beyond the name: a lead" if n == 1
            else f"{n} facts beyond the name: read the two originals together")


def _question_vs_record(ws, ix, q, r, own) -> dict | None:
    p = ws.person(q["person"])
    born = year(p.get("born"))
    names = ix.forms({"name": p["name"], "person": p["id"]})
    surnames = split(p["name"], p.get("culture", ""))["surnames"]
    if any(str(m.get("person")) == p["id"] for m in r.get("people", [])):
        return {"record": r["id"], "route": "already linked", "facts": [], "score": 0}
    best = None
    for m in r.get("people", []):
        s = max(match(n, x, p.get("culture", "")) for n in names for x in ix.forms(m))
        b = mention_birth(m, r)
        facts, route, sc = [], "", 0.0
        if s >= 0.6 and born and b and abs(born - b) > 4:
            route = f"namesake: born about {b}, not {born}"
        elif s >= 0.6:
            route, sc = "may be the same person", s * ix.rarity(m["name"])
            if born and b:
                facts.append(f"age fits: {m['name']}, born about {b}, against {born}")
                sc += 2
            if iso(p.get("born")) and iso(p["born"]) in ix.dates(r):
                facts.append(f"exact birth date {iso(p['born'])}")
                sc += 4
        elif surnames and any(surname_match(x, y) >= 0.8 for x in surnames
                              for y in split(m["name"], m.get("culture", ""))["surnames"]) \
                and m.get("role", "").lower() in CHILD and born and b and abs(born - b) <= 25:
            route, sc = "may be a brother or sister", 0.5 * ix.rarity(m["name"])
        if not route:
            continue
        for o in own if not route.startswith("namesake") else []:
            if o["id"] == r.get("copy_of") or r["id"] == o.get("copy_of"):
                continue
            sh = ix.shared(o, r)
            for f in sh["facts"]:
                if "may be chance" not in f and "people in common" not in f and not f.startswith("ages of"):
                    facts.append(f"{f} (with {o['id']})")
                    sc += 2
            for n in sh["names"]:
                if match(n["a"], p["name"]) < 0.6:
                    facts.append(f"{n['a']} is also in {o['id']}")
                    sc += 1.5
        parents = [x["name"] for x in r["people"] if x.get("role", "").lower() in HEADS]
        if parents and q.get("kind") == "parents":
            sc += 1
        facts = list(dict.fromkeys(facts))
        cand = {"record": r["id"], "title": r.get("title", ""), "route": route, "mention": m["name"], "facts": facts,
                "would_name": parents, "seen": r.get("seen", ""),
                "score": round(sc, 2), "verdict": "set aside, and write down why" if route.startswith("namesake") else verdict(len(facts), r)}
        if not best or cand["score"] > best["score"]:
            best = cand
    return best


def questions(ws: Workspace, record: str | None = None, question: str | None = None) -> list[dict]:
    """Every open question against every record. Lists what was tested, also where nothing fits."""
    ix, out = Index(ws), []
    if record and record not in {r["id"] for r in ws.records}:
        raise_missing(record)
    for q in ws.questions:
        if q.get("status", "open") != "open" or (question and q["id"] != question):
            continue
        own = [r for r in ws.records if any(str(m.get("person")) == str(q["person"]) for m in r.get("people", []))]
        tested, hits = [], []
        for r in ws.records:
            if record and r["id"] != record:
                continue
            tested.append(r["id"])
            h = _question_vs_record(ws, ix, q, r, own)
            if h and h["route"] != "already linked":
                hits.append(h)
        out.append({"question": q["id"], "text": q.get("text", ""), "person": q["person"],
                    "tested": len(tested), "hits": sorted(hits, key=lambda h: (-len(h["facts"]), -h["score"]))[:6]})
    return out


def unlinked(ws: Workspace) -> list[dict]:
    """People named in your records whom nobody has followed up, most often named first."""
    by = defaultdict(list)
    for r in ws.records:
        for m in r.get("people", []):
            if not m.get("person"):
                by[" ".join(sorted(key(w) for w in m["name"].split()))].append((m["name"], m.get("role", ""), r["id"]))
    return sorted(({"name": v[0][0], "times": len(v), "in": [f"{r} ({role or 'role not noted'})" for _, role, r in v]}
                   for v in by.values()), key=lambda x: -x["times"])
