"""The memory of the work: searches with their scope, passes that must move something, requests, registers."""
from __future__ import annotations

import datetime as dt

from .model import KitError, Workspace, _read, _write, today

OUTCOMES = ("found", "absent", "partial", "blocked")


def log_search(ws: Workspace, **s) -> dict:
    """An 'absent' is kept only with its scope. Without it the entry is stored as partial, with what is missing."""
    if s.get("outcome") not in OUTCOMES:
        raise KitError(f"outcome must be one of: {', '.join(OUTCOMES)}")
    if not s.get("collection"):
        raise KitError("Name the collection that was searched.")
    if s.get("person"):
        ws.person(s["person"])
    missing = []
    if s["outcome"] == "absent":
        if not s.get("years"):
            missing.append("the years covered")
        if not s.get("where"):
            missing.append("the place covered")
        if len(s.get("names") or []) < 2:
            missing.append("at least two spellings")
        if not s.get("relatives"):
            missing.append("a relative searched in the same collection")
        if not s.get("control"):
            missing.append("a control: a name the same search does find")
        if missing:
            s["outcome"], s["claimed"] = "partial", "absent"
    if s["outcome"] == "blocked" and not s.get("next"):
        missing.append("what would unblock it")
    s["missing"] = missing
    return ws.append("searches", {k: v for k, v in s.items() if v not in (None, "", [])})


def passes(ws) -> list[dict]:
    """Join the start and the end of each pass."""
    out = {}
    for e in ws.log("passes"):
        if e["event"] == "start":
            out[e["id"]] = dict(e, state="running")
        elif e["pass"] in out:
            out[e["pass"]].update(state="moved" if e.get("moved") else "flat", moved=e.get("moved"),
                                  tested=e.get("tested", []), ended=e["at"], next=e.get("next"))
    return list(out.values())


def flat_run(ws, line) -> int:
    n = 0
    for p in reversed([p for p in passes(ws) if p["line"].lower() == line.lower() and p["state"] != "running"]):
        if p["state"] != "flat":
            break
        n += 1
    return n


def start_pass(ws, line, question, document, held_at, method, untried=None) -> dict:
    for label, v in (("question", question), ("document", document), ("held at", held_at), ("method", method)):
        if not (v or "").strip():
            raise KitError(f"Name the {label} first. A pass without it is browsing.")
    running = [p for p in passes(ws) if p["state"] == "running" and p["line"].lower() == line.lower()]
    if running:
        raise KitError(f"Pass {running[0]['id']} on this line is still open. End it first.")
    flat = flat_run(ws, line)
    if flat >= 2:
        used = {p["method"].lower() for p in passes(ws) if p["line"].lower() == line.lower()}
        if method.lower() in used:
            raise KitError(f"The last {flat} passes on '{line}' moved nothing. Change the method: "
                           f"{method!r} was already used. Used so far: {', '.join(sorted(used))}.")
        if len(untried or []) < 3:
            raise KitError(f"The last {flat} passes on '{line}' moved nothing. List three methods not tried yet "
                           "(--untried 'a; b; c') and take the cheapest.")
    return ws.append("passes", {"event": "start", "line": line, "question": question, "document": document,
                                "held_at": held_at, "method": method, "untried": untried or []})


def end_pass(ws, pass_id, moved=None, tested=None, next_step=None) -> dict:
    p = next((p for p in passes(ws) if p["id"] == pass_id), None)
    if not p:
        raise KitError(f"No pass {pass_id}")
    if p["state"] != "running":
        raise KitError(f"Pass {pass_id} has already ended.")
    openq = {q["id"] for q in ws.questions if q.get("status", "open") == "open"}
    if moved and openq and not tested:
        raise KitError("Something moved, so test it against the open questions first: atlas.py connect --record ID. "
                       "Then list the questions with --tested. Open now: " + ", ".join(sorted(openq)))
    if not moved and not next_step:
        raise KitError("Nothing moved. Say what to do next with --next, so the following pass starts there.")
    return ws.append("passes", {"event": "end", "pass": pass_id, "moved": moved, "tested": tested or [], "next": next_step})


def add_request(ws, document, office, settles, free_checked, person=None, cost=None, url=None) -> dict:
    if len((free_checked or "").split()) < 5:
        raise KitError("Before paying: say which free records would answer the same question, that you searched "
                       "them, and what you found (--free-checked).")
    return ws.append("requests", {k: v for k, v in dict(event="draft", document=document, office=office, settles=settles,
                     free_checked=free_checked, person=person, cost=cost, url=url).items() if v})


def request_event(ws, rid, event, note=None, date=None) -> dict:
    if rid not in {r["id"] for r in requests(ws)}:
        raise KitError(f"No request {rid}")
    return ws.append("requests", {"event": event, "request": rid, "date": date or today().isoformat(), "note": note})


def requests(ws) -> list[dict]:
    out = {}
    for e in ws.log("requests"):
        if e["event"] == "draft":
            out[e["id"]] = dict(e, state="draft")
        elif e.get("request") in out:
            r = out[e["request"]]
            r["state"] = e["event"]
            r[e["event"]] = e["date"]
            if e.get("note"):
                r["note"] = e["note"]
    for r in out.values():
        if r["state"] == "sent":
            r["days_waiting"] = (today() - dt.date.fromisoformat(r["sent"])).days
    return list(out.values())


class Register:
    """Find a surname in ordered, unindexed scans by halving the range, then read the whole run."""

    def __init__(self, ws: Workspace, name: str):
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in name)
        self.path = ws.root / "log" / "registers" / f"{safe}.json"
        self.d = _read(self.path, None)

    def start(self, target, first, last, title=""):
        if self.d:
            raise KitError(f"{self.path.name} exists. Go on with: register look")
        if first > last:
            raise KitError("The first frame must not be after the last.")
        self.d = {"title": title, "target": target, "first": first, "last": last, "looks": [], "read": []}
        self._save()
        return self.status()

    def _save(self):
        _write(self.path, self.d)

    @staticmethod
    def _k(s):
        from .names import key
        return key(s)

    def look(self, frame, top, bottom=None):
        self._need()
        if not self.d["first"] <= frame <= self.d["last"]:
            raise KitError(f"Frame {frame} is outside {self.d['first']} to {self.d['last']}.")
        self.d["looks"] = [x for x in self.d["looks"] if x["frame"] != frame]
        self.d["looks"].append({"frame": frame, "top": top, "bottom": bottom or top})
        self.d["looks"].sort(key=lambda x: x["frame"])
        self._save()
        return self.status()

    def mark_read(self, a, b, found=None):
        self._need()
        self.d["read"].append({"from": min(a, b), "to": max(a, b), "found": found})
        self._save()
        return self.status()

    def _need(self):
        if not self.d:
            raise KitError("Start this register first: register start NAME --target SURNAME --first 1 --last 900")

    def status(self) -> dict:
        self._need()
        d, t = self.d, self._k(self.d["target"])
        looks = d["looks"]
        for a, b in zip(looks, looks[1:]):
            if self._k(a["bottom"]) > self._k(b["top"]):
                return {"state": "order broken", "say": f"Frame {a['frame']} ends at {a['bottom']!r}, but frame {b['frame']} "
                        f"starts at {b['top']!r}. The scans are not in one order here. Look for sections or supplements, "
                        "or read the frames one after another."}
        lo, hi = d["first"], d["last"]
        for x in looks:
            if self._k(x["bottom"]) < t:
                lo = max(lo, x["frame"])
            if self._k(x["top"]) > t:
                hi = min(hi, x["frame"])
        found = [r["found"] for r in d["read"] if r.get("found")]
        if found:
            return {"state": "found", "say": f"Found: {'; '.join(found)}. Cite the roll, the frame and the printed page."}
        # every frame that could hold the name, with its neighbours
        need = set(range(lo, hi + 1))
        if len(need) > 12 and not any(self._k(x["top"]) <= t <= self._k(x["bottom"]) for x in looks):
            mid = (lo + hi) // 2
            taken = {x["frame"] for x in looks}
            free = [f for k in range(hi - lo) for f in (mid + k, mid - k) if lo < f < hi and f not in taken]
            return {"state": "searching", "next_frame": free[0], "range": [lo, hi],
                    "say": f"Open frame {free[0]} and note the first and last name on it."}
        seen = {f for r in d["read"] for f in range(r["from"], r["to"] + 1)}
        left = sorted(need - seen)
        if left:
            return {"state": "read the run", "range": [lo, hi], "unread": left,
                    "say": f"Read every frame from {left[0]} to {left[-1]}, also under other spellings. "
                           "Sampled frames alone can never support 'not there'."}
        return {"state": "absent from the ordered run", "range": [lo, hi],
                "say": f"{d['target']} is not in frames {lo} to {hi}. Before you log it as absent, check supplements, "
                       "missing frames and the end of the previous roll."}
