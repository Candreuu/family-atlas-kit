"""Which records should exist for a person, which are found, and which empty cell to work next."""
from __future__ import annotations

import json
from functools import lru_cache

from .model import KIT, Workspace, parse_date, today, year
from .places import covers, region


@lru_cache(maxsize=1)
def rules() -> list[dict]:
    return json.loads((KIT / "knowledge" / "records.json").read_text(encoding="utf-8"))["rules"]


def places_of(ws: Workspace, pid: str) -> list[tuple[str, int | None, int | None]]:
    p = ws.person(pid)
    out = []
    born, died = year(p.get("born")), year(p.get("died"))
    if p.get("birthplace"):
        out.append((p["birthplace"], born, None))
    for x in p.get("places", []):
        out.append((x["place"], x.get("from") or x.get("year"), x.get("to") or x.get("year")))
    for s in p["spouses"]:
        if s.get("place"):
            out.append((s["place"], year(s.get("married")), year(s.get("married"))))
    for r in ws.records:
        if r.get("place") and any(str(m.get("person")) == pid for m in r.get("people", [])):
            y = year(r.get("date"))
            out.append((r["place"], y, y))
    if p.get("deathplace"):
        out.append((p["deathplace"], None, died))
    return out


def regions_in(ws: Workspace, pid: str, y: int | None) -> dict[str, str]:
    """Regions where the person may have been in a year, with how sure that is."""
    known = [(region(p), a, b) for p, a, b in places_of(ws, pid)]
    codes = {c for c, _, _ in known if c}
    if len(codes) == 1 and len({c for c, _, _ in known}) == 1:
        return {codes.pop(): "only place known"}
    out = {}
    for c, a, b in known:
        if not c:
            continue
        near = y is not None and any(v is not None and abs(v - y) <= 5 for v in (a, b))
        inside = y is not None and a is not None and b is not None and a <= y <= b
        if near or inside:
            out[c] = "there about then"
        else:
            out.setdefault(c, "there at some time")
    return out


def _found(ws, pid, rule, y):
    for r in ws.records:
        if not any(str(m.get("person")) == pid for m in r.get("people", [])):
            continue
        ry = year(r.get("date"))
        if r.get("rule") == rule["id"] and (y is None or ry == y):
            return r
        if rule["kind"] != r.get("kind"):
            continue
        if y is not None and ry == y:
            return r
        if y is None and rule["kind"] != "census":
            return r
    return None


def _searched(ws, pid, rule, y):
    hits = [s for s in ws.log("searches") if s.get("person") == pid and s.get("rule") == rule["id"]
            and (y is None or not s.get("years") or s["years"][0] <= y <= s["years"][-1])]
    return hits[-1] if hits else None


def expected(ws: Workspace, pid: str) -> list[dict]:
    pid = str(pid)
    p = ws.person(pid)
    b = parse_date(p.get("born"))
    born = b["year"]
    died = year(p.get("died"))
    living = ws.is_living(pid)
    last = died or (today().year if living else (born + 90 if born else None))
    marriages = [(year(s.get("married")), s.get("place")) for s in p["spouses"]]
    homes = [region(x) for x, _, _ in places_of(ws, pid)]
    immigrant = bool(p.get("birthplace")) and any(h and h.split("-")[0] != (region(p["birthplace"]) or "").split("-")[0]
                                                  for h in homes)
    cells = []

    def cell(rule, y, code, sure):
        rec, tried = _found(ws, pid, rule, y), _searched(ws, pid, rule, y)
        if rec:
            state = "found" if rec.get("seen") == "image" else "index only"
        elif tried:
            state = {"absent": "absent", "blocked": "blocked"}.get(tried["outcome"], "partly searched")
        else:
            state = "open"
        cells.append({"rule": rule["id"], "record": rule["name"], "kind": rule["kind"], "year": y, "where": code or "",
                      "sure": sure, "state": state, "evidence": rec["id"] if rec else tried["id"] if tried else None,
                      "names_parents": bool(rule.get("names_parents")), "household": bool(rule.get("household")),
                      "note": rule.get("note", ""), "source": rule.get("source"), "checked": rule.get("checked"),
                      "age": y - born if y and born else None})

    matched_events = set()
    for rule in sorted(rules(), key=lambda r: bool(r.get("fallback"))):
        if rule.get("sex") and p.get("sex") and p["sex"] != rule["sex"]:
            continue
        if rule.get("born") and born and not rule["born"][0] <= born <= rule["born"][1]:
            continue
        if rule.get("born") and not born:
            continue
        if rule.get("immigrant") and not immigrant:
            continue
        if rule.get("event"):
            ev = rule["event"]
            spots = {"born": [(born, p.get("birthplace"))], "died": [(died, p.get("deathplace"))] if not living else [],
                     "married": marriages}[ev]
            for y, place in spots:
                code = region(place) if place else None
                if not covers(rule["where"], code):
                    continue
                if y and (y < rule.get("from", 0) or y > rule.get("to", 9999)):
                    continue
                tag = (rule["kind"], y, code)
                if rule.get("fallback") and tag in matched_events:
                    continue
                matched_events.add(tag)
                if rule["kind"] == "baptism":
                    matched_events.add(("birth", y, code))
                cell(rule, y, code, "" if place else "place not known")
        else:
            if not born:
                continue
            years = [rule["years"][0]] if rule.get("span") else rule["years"]
            for y in years:
                if rule.get("span"):
                    if (last and last < rule["years"][0]) or born > rule["years"][1]:
                        continue
                    code = next((c for c in regions_in(ws, pid, None) if covers(rule["where"], c)), None)
                    if code:
                        cell(rule, None, code, "")
                    continue
                if y < born or (last and y > last):
                    continue
                for code, sure in regions_in(ws, pid, y).items():
                    if covers(rule["where"], code):
                        cell(rule, y, code, sure)
                        break
    return sorted(cells, key=lambda c: (c["year"] or 0, c["rule"]))


def score(ws, pid, c, generation) -> tuple[int, list[str]]:
    p = ws.person(pid)
    s, why = 0, []
    missing = len([x for x in p["parents"] if x in ws.people]) < 2
    if missing and c["names_parents"]:
        s += 4
        why.append("names the parents, who are unknown")
    if missing and c["household"] and c["age"] is not None and 0 <= c["age"] <= 18:
        s += 5
        why.append(f"a child of about {c['age']} in the parents' household")
    if c["state"] == "index only":
        s += 3
        why.append("already located; the page itself is unread")
    if c["household"]:
        s += 1
    if c["sure"] in ("only place known", "there about then"):
        s += 1
    if not p.get("born") or not c["checked"]:
        s -= 1
    if c["state"] == "blocked":
        s -= 6
    s -= min(generation.get(pid, 6), 6) // 2
    return s, why


def next_cells(ws: Workspace, pid: str | None = None, limit: int = 10) -> list[dict]:
    gen = ws.generation()
    ids = [str(pid)] if pid else (list(gen) or list(ws.people))
    out = []
    for i in ids:
        if ws.is_living(i) and not pid:
            continue
        for c in expected(ws, i):
            if c["state"] in ("found", "absent"):
                continue
            s, why = score(ws, i, c, gen)
            out.append({"person": i, "name": ws.person(i)["name"], **{k: c[k] for k in ("record", "year", "where", "state", "rule", "note", "source")},
                        "dates_checked": bool(c["checked"]), "score": s, "why": "; ".join(why)})
    return sorted(out, key=lambda c: (-c["score"], c["person"], c["year"] or 0))[:limit]


def limits(ws: Workspace) -> str | None:
    """What this tree cannot tell us yet. An empty list from a tree without dates is not good news."""
    n = len(ws.people)
    undated = sum(not year(p.get("born")) for p in ws.people.values())
    living = sum(ws.is_living(i) for i in ws.people)
    if not n:
        return "Nobody is in the tree yet."
    if undated * 2 >= n:
        return (f"{undated} of {n} people have no birth year, so {living} are treated as living and most checks have nothing to work with. "
                "Give people a birth year first. 'About 1890' is enough.")
    return f"{undated} of {n} people have no birth year. Records are not worked out for them." if undated else None


def death_sweep(ws: Workspace) -> list[dict]:
    """Everyone without a death on file, including those marked living. The flag is a claim too."""
    out = []
    for pid, p in ws.people.items():
        if p.get("died"):
            continue
        done = [s for s in ws.log("searches") if s.get("person") == pid and s.get("kind") == "death"]
        born = ws.latest_birth(pid)
        spouse = [ws.people[s["id"]]["name"] for s in p["spouses"] if s["id"] in ws.people]
        kin = [q for q in [*ws.siblings(pid), *(ws.people[x] for x in p["parents"] if x in ws.people),
                           *(ws.people[s["id"]] for s in p["spouses"] if s["id"] in ws.people)] if q.get("buried")]
        out.append({"person": pid, "name": p["name"], "born": year(p.get("born")), "treated_as": "living" if ws.is_living(pid) else "dead",
                    "age_now": today().year - born if born else None, "searches": [s["id"] for s in done],
                    "also_search_as": [n.split()[-1] for n in spouse],
                    "start_at": sorted({f"{q['buried']} (grave of {q['name']})" for q in kin})})
    return sorted(out, key=lambda x: (bool(x["searches"]), -(x["age_now"] or 0)))
