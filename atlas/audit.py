"""Find what cannot be true in a tree, and what is claimed without support."""
from __future__ import annotations

from .model import LIFESPAN, Workspace, parse_date, today, year
from .names import match

FLOOR = 1500


def audit(ws: Workspace) -> list[dict]:
    out = []

    def say(level, pid, what, fix):
        out.append({"level": level, "person": pid, "name": ws.people[pid]["name"], "problem": what, "next": fix})

    cited = {}
    for r in ws.records:
        for m in r.get("people", []):
            if m.get("person"):
                cited.setdefault(str(m["person"]), []).append(r)
    for r in ws.records:
        for m in r.get("people", []):
            if m.get("person") and str(m["person"]) not in ws.people:
                out.append({"level": "error", "person": None, "name": m["name"], "problem":
                            f"record {r['id']} links to person {m['person']}, who does not exist", "next": "fix the link"})
    for pid, p in ws.people.items():
        b, d = year(p.get("born")), year(p.get("died"))
        bd, dd = parse_date(p.get("born")), parse_date(p.get("died"))
        rough = 5 if bd.get("vague") or dd.get("vague") else 0
        if b and d and d + rough < b:
            say("error", pid, f"died {d}, before the birth in {b}", "reread both records")
        if b and d and d - b > LIFESPAN:
            say("error", pid, f"lived {d - b} years", "two people of one name may be merged here")
        if b and b < FLOOR:
            say("warning", pid, f"born {b}: ordinary families have no parish registers this early",
                "check whether this line was copied from a tree; ask for the document of each link")
        if p.get("living") is True and b and today().year - b > LIFESPAN:
            say("warning", pid, f"marked living, but would be about {today().year - b}", "run the death search")
        if len([x for x in p["parents"]]) > 2:
            say("warning", pid, f"{len(p['parents'])} parents listed", "separate birth, adoptive and step-parents")
        for x in p["parents"]:
            if x not in ws.people:
                say("error", pid, f"parent {x} does not exist", "add the parent or remove the link")
                continue
            q = ws.people[x]
            qb, qd = year(q.get("born")), year(q.get("died"))
            if qb and b:
                gap = b - qb
                top = 55 if q.get("sex") == "F" else 85
                if gap < 13:
                    say("error", pid, f"{q['name']} was {gap} at this birth", "a generation may be missing or merged")
                elif gap > top:
                    say("warning", pid, f"{q['name']} was {gap} at this birth", "check for a second person of that name")
            if qd and b and b > qd + (0 if q.get("sex") == "F" else 1):
                say("error", pid, f"born {b}, after {q['name']} died in {qd}", "one of the three facts is wrong")
        for s in p["spouses"]:
            if s["id"] not in ws.people:
                say("error", pid, f"spouse {s['id']} does not exist", "add the spouse or remove the link")
            m = year(s.get("married"))
            if m and b and m - b < 13:
                say("error", pid, f"married at {m - b}", "check the marriage belongs to this person")
            if m and d and m > d:
                say("error", pid, f"married in {m}, after dying in {d}", "check for a namesake")
        up, stack = set(), list(p["parents"])
        while stack:
            x = stack.pop()
            if x == pid:
                say("error", pid, "is their own ancestor", "break the loop")
                break
            if x in ws.people and x not in up:
                up.add(x)
                stack += ws.people[x]["parents"]
        tier = p.get("tier")
        reads = [r for r in cited.get(pid, []) if r.get("seen") == "image"]
        if tier == "Record" and not reads:
            say("warning", pid, "tier Record, but no record on file was read as an image",
                "open the original, or lower the tier")
        if tier == "Probable" and not p.get("reasoning"):
            say("warning", pid, "tier Probable without the reasoning written down", "write why in 'reasoning'")
        if len(p["parents"]) and not p.get("parents_basis"):
            say("note", pid, "no basis given for the parent link", "name the record that states or implies it in 'parents_basis'")
    ids = list(ws.people)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            p, q = ws.people[a], ws.people[b]
            x, y = year(p.get("born")), year(q.get("born"))
            if x and y and abs(x - y) <= 2 and match(p["name"], q["name"]) >= 0.85:
                dx, dy = year(p.get("died")), year(q.get("died"))
                if not (dx and dy and abs(dx - dy) > 2):
                    say("warning", a, f"may be the same person as {q['name']} (id {b})", "compare parents, spouse and place before merging")
    order = {"error": 0, "warning": 1, "note": 2}
    return sorted(out, key=lambda x: order[x["level"]])
