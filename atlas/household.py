"""Look for the household, not the child. A child has almost no records of their own."""
from __future__ import annotations

from .coverage import expected, places_of
from .model import Workspace, parse_date, year
from .names import given_groups, key, split


def age_table(ws: Workspace, pid: str) -> dict:
    p = ws.person(pid)
    born = parse_date(p.get("born"))
    if not born["year"]:
        return {"person": p["id"], "name": p["name"], "rows": [],
                "problem": "No birth year. Take one from a marriage, death or census age first, even a rough one."}
    n = split(p["name"], p.get("culture", ""))
    first = n["given"][0] if n["given"] else p["name"]
    forms = [first] + [x for g in given_groups() if key(first) in {key(y) for y in g} for x in g if key(x) != key(first)][:5]
    rows = []
    for c in expected(ws, pid):
        if c["kind"] != "census" or c["age"] is None or not 0 <= c["age"] <= 20:
            continue
        lo, hi = max(0, c["age"] - 2), c["age"] + 2
        rows.append({"year": c["year"], "record": c["record"], "rule": c["rule"], "where": c["where"], "sure": c["sure"],
                     "age": c["age"], "state": c["state"],
                     "ask": f"Which household in {c['where'] or 'the likely place'} in {c['year']} has a child called "
                            f"{first}, aged {lo} to {hi}?",
                     "fields": {"given name": forms, "surname": n["surnames"] + ["(leave blank)"],
                                "birth year": f"{born['year'] - 2} to {born['year'] + 2}",
                                "relationship": "child, step-child, grandchild, niece, nephew, boarder"}})
    known = sorted({x for x, _, _ in places_of(ws, pid)})
    out = {"person": p["id"], "name": p["name"], "born": p.get("born"), "places": known, "rows": rows}
    if not rows:
        out["problem"] = ("No census on file falls in this childhood for the places known. Use baptisms of siblings, "
                          "school lists, directories or passenger lists, or add a place.")
    return out


def easiest_sibling(ws: Workspace, pid: str) -> list[dict]:
    """Rank siblings, proven or possible, by how likely a record of theirs names the parents."""
    p = ws.person(pid)
    surname = {key(x) for x in split(p["name"], p.get("culture", ""))["surnames"]}
    born = year(p.get("born"))
    out = []
    proven = {s["id"] for s in ws.siblings(pid)}
    for q in ws.people.values():
        if q["id"] == p["id"]:
            continue
        possible = False
        if q["id"] not in proven:
            same = surname & {key(x) for x in split(q["name"], q.get("culture", ""))["surnames"]}
            qb = year(q.get("born"))
            possible = bool(same and born and qb and abs(born - qb) <= 25 and q["id"] not in p["parents"]
                            and p["id"] not in q["parents"] and not p["parents"])
            if not possible:
                continue
        why, s = [], 3 if not possible else 0
        if q["spouses"]:
            s += 3
            why.append("married: the marriage record may name both parents")
        b, d = year(q.get("born")), year(q.get("died"))
        if d and b and d - b < 21:
            s += 4
            why.append("died young: the death record was filled in by a parent")
        elif d:
            s += 2
            why.append("death record may name the parents")
        held = [r["id"] for r in ws.records if any(str(m.get("person")) == q["id"] for m in r.get("people", []))]
        if held:
            why.append(f"already on file: {', '.join(held)}")
            s += 2
        out.append({"person": q["id"], "name": q["name"], "relation": "possible sibling: same surname only, prove it"
                    if possible else "sibling on file", "why": why, "score": s})
    return sorted(out, key=lambda x: -x["score"])
