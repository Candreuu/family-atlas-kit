"""One command for everything: python3 atlas.py COMMAND. Add --json for a program to read."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, audit, companions, connect, coverage, gedcom, household, media, names, report, share, worklog
from .model import KitError, Workspace, init, year


def words(s):
    return [x.strip() for x in s.split(";" if ";" in s else ",") if x.strip()]


def span(s):
    y = [int(x) for x in s.replace("to", "-").split("-") if x.strip()]
    return [y[0], y[-1]]


def yes(s):
    if s.lower() not in ("yes", "no"):
        raise argparse.ArgumentTypeError("yes or no")
    return s.lower() == "yes"


def build():
    p = argparse.ArgumentParser(prog="atlas.py", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-w", "--workspace", default=os.environ.get("ATLAS_WORKSPACE", "."), help="your family folder (default: this folder)")
    common.add_argument("--json", action="store_true", help="answer as JSON")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def cmd(name, text, parent=sub):
        return parent.add_parser(name, help=text, description=text, parents=[common])

    def group(name, text):
        g = sub.add_parser(name, help=text, description=text)
        return g.add_subparsers(dest="sub", required=True, metavar="ACTION")

    a = cmd("init", "start a family folder, outside the kit")
    a.add_argument("folder")
    a.add_argument("--title", default="Our family")
    a.add_argument("--gedcom", help="a tree file to begin with")
    a = cmd("status", "where the work stands")
    a = cmd("people", "list people and ids")
    a.add_argument("find", nargs="?")
    a = cmd("records", "list the records on file")
    a = cmd("names", "every spelling to search for a name")
    a.add_argument("name")
    a.add_argument("--culture", default="", help="es, pt, ga (Irish), or leave out")
    a.add_argument("--married", type=words, default=[], help="husband's or wife's names: 'Tom Keane; Al Roth'")
    a = cmd("household", "the child's age in every census, and the question to ask of each")
    a.add_argument("person")
    a = cmd("coverage", "records that should exist, and which are found")
    a.add_argument("person")
    a = cmd("next", "the best empty cells to work now")
    a.add_argument("person", nargs="?")
    a.add_argument("--limit", type=int, default=10)
    a = cmd("deaths", "everyone without a death on file, also those marked living")
    a = cmd("connect", "test what you hold against what you do not know")
    a.add_argument("--record", help="only this record: run it for each new find")
    a.add_argument("--question", help="only this open question")
    a = cmd("audit", "find what cannot be true in the tree")
    q = group("question", "open questions")
    a = cmd("add", "add an open question", q)
    a.add_argument("person")
    a.add_argument("text")
    a.add_argument("--kind", default="parents", choices=["parents", "birthplace", "identity", "death", "other"])
    a.add_argument("--document", default="", help="the document that would answer it")
    a.add_argument("--held-at", default="")
    a = cmd("close", "close a question", q)
    a.add_argument("id")
    a.add_argument("--because", required=True)
    cmd("list", "list the questions", q)
    s = group("search", "the log of searches")
    a = cmd("log", "log one search, with its scope", s)
    a.add_argument("--person")
    a.add_argument("--rule", help="record rule id from 'coverage'")
    a.add_argument("--kind", help="for a death search: death")
    a.add_argument("--collection", required=True)
    a.add_argument("--where")
    a.add_argument("--years", type=span)
    a.add_argument("--names", type=words, default=[])
    a.add_argument("--relatives", type=words, default=[])
    a.add_argument("--control", help="a name the same search does find")
    a.add_argument("--outcome", required=True, choices=worklog.OUTCOMES)
    a.add_argument("--result")
    a.add_argument("--url")
    a.add_argument("--next")
    cmd("list", "list the searches", s)
    s = group("pass", "one unit of work, with one question")
    a = cmd("start", "start a pass", s)
    a.add_argument("line", help="the family line")
    for x in ("question", "document", "held-at", "method"):
        a.add_argument(f"--{x}", required=True)
    a.add_argument("--untried", type=words, default=[], help="after two flat passes: three methods not tried yet")
    a = cmd("end", "end a pass", s)
    a.add_argument("id")
    a.add_argument("--moved", help="what changed, with its record. Leave out if nothing did")
    a.add_argument("--tested", type=words, default=[], help="the open questions tested against the new fact")
    a.add_argument("--next")
    cmd("list", "list the passes", s)
    s = group("request", "copies to order, once free records are used up")
    a = cmd("add", "plan a request", s)
    a.add_argument("document")
    a.add_argument("--office", required=True)
    a.add_argument("--settles", required=True, help="the question it answers")
    a.add_argument("--free-checked", required=True, help="which free records you searched first, and the result")
    a.add_argument("--person")
    a.add_argument("--cost")
    a.add_argument("--url")
    for x in ("sent", "answered", "dropped"):
        a = cmd(x, f"mark a request as {x}", s)
        a.add_argument("id")
        a.add_argument("--date")
        a.add_argument("--note")
    cmd("list", "list the requests", s)
    s = group("register", "find a name in ordered scans that have no index")
    a = cmd("start", "start on a roll or a book", s)
    a.add_argument("name")
    a.add_argument("--target", required=True)
    a.add_argument("--first", type=int, required=True)
    a.add_argument("--last", type=int, required=True)
    a.add_argument("--title", default="")
    a = cmd("look", "note the first and last name on a frame", s)
    a.add_argument("name")
    a.add_argument("frame", type=int)
    a.add_argument("top")
    a.add_argument("bottom", nargs="?")
    a = cmd("read", "mark frames as read in full", s)
    a.add_argument("name")
    a.add_argument("start", type=int)
    a.add_argument("end", type=int)
    a.add_argument("--found")
    a = cmd("status", "the next frame to open", s)
    a.add_argument("name")
    s = group("report", "research write-ups")
    a = cmd("new", "write an empty report", s)
    a.add_argument("title")
    a = cmd("check", "check a report before anyone relies on it", s)
    a.add_argument("file")
    s = group("media", "photos, films and recordings")
    a = cmd("scan", "catalogue a folder; files are not changed", s)
    a.add_argument("folder", nargs="?")
    a = cmd("tag", "say who, when and where", s)
    a.add_argument("id")
    a.add_argument("--people", type=words, default=[])
    for x in ("when", "place", "title", "said-by"):
        a.add_argument(f"--{x}")
    a.add_argument("--share", type=yes, metavar="yes|no")
    cmd("gaps", "what nobody has named or dated yet", s)
    a = cmd("reel", "make the page that relatives open", s)
    a.add_argument("folder")
    a.add_argument("--title")
    a.add_argument("--living-agreed", action="store_true", help="the living people shown have agreed")
    a = cmd("receive", "read the file a relative sent back", s)
    a.add_argument("file")
    cmd("inbox", "what relatives said, still to decide", s)
    a = cmd("decide", "keep, ask more, or set aside", s)
    a.add_argument("id")
    a.add_argument("decision", choices=["keep", "ask", "aside"])
    a.add_argument("--note")
    s = group("share", "copies that leave this machine")
    a = cmd("make", "write a copy without living people", s)
    a.add_argument("folder")
    a = cmd("check", "look for living people, contact details, keys and private words", s)
    a.add_argument("target")
    a.add_argument("--words", help="a text file with your own private words, one on each line")
    a = cmd("export", "write the whole tree as GEDCOM, living people included")
    a.add_argument("file")
    a = cmd("companions", "other projects that fit beside this kit")
    a.add_argument("get", nargs="?", help="fetch one by its id")
    a.add_argument("--to", default="..", help="folder to put it in")
    return p


def run(a):
    c, s = a.cmd, getattr(a, "sub", None)
    if c == "init":
        if a.gedcom:
            gedcom.load(a.gedcom)
        root = init(a.folder, a.title)
        out = {"folder": str(root)}
        if a.gedcom:
            out |= gedcom.import_into(Workspace(root), a.gedcom)
        return out | {"next": "Open this folder with your agent and say: start with the person I know best."}
    if c == "names":
        return names.variants(a.name, a.culture, a.married)
    if c == "companions":
        return companions.fetch(a.get, a.to) if a.get else companions.listing()
    if c == "report" and s == "check":
        return report.check(_text(a.file))
    if c == "share" and s == "check":
        try:
            ws = Workspace(a.workspace)
        except KitError:
            ws = None
        out = share.check(ws, a.target, _text(a.words).splitlines() if a.words else None)
        if not ws:
            out["limits"] = "No family folder was given (-w), so the names of living people were not checked. " + out["limits"]
        return out
    ws = Workspace(a.workspace)
    if c == "status":
        return status(ws)
    if c == "people":
        rows = [{"id": i, "name": p["name"], "born": p.get("born", ""), "died": p.get("died", ""), "tier": p.get("tier", "")} for i, p in ws.people.items()]
        if a.find:
            rows = [r for r in rows if names.key(a.find) in names.key(r["name"]) or names.match(a.find, r["name"]) >= 0.6]
        return rows
    if c == "records":
        return [{"id": r["id"], "title": r.get("title", ""), "date": r.get("date", ""), "seen": r.get("seen", ""), "people": len(r.get("people", []))} for r in ws.records]
    if c == "household":
        return {**household.age_table(ws, a.person), "siblings": household.easiest_sibling(ws, a.person)[:8]}
    if c == "coverage":
        return coverage.expected(ws, a.person)
    if c == "next":
        return coverage.next_cells(ws, a.person, a.limit)
    if c == "deaths":
        return coverage.death_sweep(ws)
    if c == "connect":
        out = {"questions": connect.questions(ws, a.record, a.question)}
        if not a.question:
            out["records_to_read_together"] = connect.pairs(ws, a.record)
            if not a.record:
                out["named_but_not_followed_up"] = connect.unlinked(ws)[:15]
        return out
    if c == "audit":
        return audit.audit(ws)
    if c == "question":
        if s == "add":
            ws.person(a.person)
            q = {"id": f"q{len(ws.questions) + 1}", "person": a.person, "kind": a.kind, "text": a.text, "document": a.document, "held_at": a.held_at, "status": "open"}
            ws.questions.append(q)
            ws.save_questions()
            return q
        if s == "close":
            q = next((q for q in ws.questions if q["id"] == a.id), None)
            if not q:
                raise KitError(f"No question {a.id}")
            q.update(status="closed", because=a.because)
            ws.save_questions()
            return q
        return ws.questions
    if c == "search":
        if s == "list":
            return ws.log("searches")
        keep = ("person", "rule", "kind", "collection", "where", "years", "names", "relatives", "control", "outcome", "result", "url", "next")
        return worklog.log_search(ws, **{k: getattr(a, k) for k in keep})
    if c == "pass":
        if s == "start":
            return worklog.start_pass(ws, a.line, a.question, a.document, a.held_at, a.method, a.untried)
        if s == "end":
            return worklog.end_pass(ws, a.id, a.moved, a.tested, a.next)
        return worklog.passes(ws)
    if c == "request":
        if s == "add":
            return worklog.add_request(ws, a.document, a.office, a.settles, a.free_checked, a.person, a.cost, a.url)
        if s == "list":
            return worklog.requests(ws)
        return worklog.request_event(ws, a.id, s, a.note, a.date)
    if c == "register":
        r = worklog.Register(ws, a.name)
        return {"start": lambda: r.start(a.target, a.first, a.last, a.title), "look": lambda: r.look(a.frame, a.top, a.bottom),
                "read": lambda: r.mark_read(a.start, a.end, a.found), "status": r.status}[s]()
    if c == "report":
        safe = " ".join("".join(ch if ch.isalnum() or ch in " -" else " " for ch in a.title).split())
        path = ws.root / "reports" / f"{safe}.md"
        if path.exists():
            raise KitError(f"{path} exists already.")
        path.parent.mkdir(exist_ok=True)
        path.write_text(report.TEMPLATE.format(title=a.title), encoding="utf-8")
        return {"file": str(path)}
    if c == "media":
        return {"scan": lambda: media.scan(ws, a.folder), "gaps": lambda: media.gaps(ws), "inbox": lambda: media.inbox(ws),
                "tag": lambda: media.tag(ws, a.id, a.people, a.when, a.place, a.title, a.share, a.said_by),
                "reel": lambda: media.reel(ws, a.folder, a.title, a.living_agreed), "receive": lambda: media.receive(ws, a.file),
                "decide": lambda: media.decide(ws, a.id, a.decision, a.note)}[s]()
    if c == "share":
        return share.make(ws, a.folder)
    if c == "export":
        with open(a.file, "x", encoding="utf-8") as f:
            f.write(gedcom.dump(ws.people))
        return {"file": a.file, "people": len(ws.people), "warning": "Living people are in this file. To share, use: share make"}


def status(ws) -> dict:
    ps, rq = worklog.passes(ws), worklog.requests(ws)
    openq = [q for q in ws.questions if q.get("status", "open") == "open"]
    au = audit.audit(ws)
    return {"title": ws.family.get("title"), "people": len(ws.people), "records": len(ws.records),
            "treated_as_living": sum(ws.is_living(i) for i in ws.people), "born_unknown": sum(not year(p.get("born")) for p in ws.people.values()),
            "open_questions": [f"{q['id']}: {q['text']}" for q in openq], "running_passes": [f"{p['id']}: {p['question']}" for p in ps if p["state"] == "running"],
            "lines_stuck": sorted({p["line"] for p in ps if worklog.flat_run(ws, p["line"]) >= 2}),
            "requests_waiting": [f"{r['id']}: {r['document']} ({r['days_waiting']} days)" for r in rq if r["state"] == "sent"],
            "tree_errors": sum(x["level"] == "error" for x in au), "tree_warnings": sum(x["level"] == "warning" for x in au),
            "memories_waiting": sum(m["decision"] == "waiting" for m in media.inbox(ws)),
            "limits": coverage.limits(ws),
            "last_step": next((p.get("next") for p in reversed(ps) if p.get("next")), None)}


def _text(path):
    with open(os.path.expanduser(path), encoding="utf-8") as f:
        return f.read()


def show(x, depth=0):
    pad = "  " * depth
    if isinstance(x, dict):
        for k, v in x.items():
            if v in (None, "", [], {}):
                continue
            label = k.replace("_", " ")
            if isinstance(v, (dict, list)) and not (isinstance(v, list) and all(not isinstance(i, (dict, list)) for i in v) and len(str(v)) < 90):
                print(f"{pad}{label}:")
                show(v, depth + 1)
            else:
                print(f"{pad}{label}: {', '.join(map(str, v)) if isinstance(v, list) else v}")
    elif isinstance(x, list):
        if not x:
            print(f"{pad}Nothing.")
        for i in x:
            if isinstance(i, dict):
                simple = {k: v for k, v in i.items() if v not in (None, "", [], {}, False)}
                if all(not isinstance(v, (dict, list)) for v in simple.values()) and len(simple) <= 6:
                    print(f"{pad}- " + " | ".join(str(v) for v in simple.values()))
                else:
                    print(f"{pad}-")
                    show(simple, depth + 1)
            else:
                print(f"{pad}- {i}")
    else:
        print(f"{pad}{x}")


def main(argv=None) -> int:
    a = build().parse_args(argv)
    try:
        out = run(a)
    except (KitError, OSError) as e:
        print(json.dumps({"error": str(e)}) if getattr(a, "json", False) else f"Stopped: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False)) if a.json else show(out)
    if a.cmd in ("next", "deaths", "audit"):
        note = coverage.limits(Workspace(a.workspace))
        if note:
            print(f"Note: {note}", file=sys.stderr)
    if isinstance(out, dict) and (out.get("ready") is False or out.get("clean") is False):
        return 1
    return 0
