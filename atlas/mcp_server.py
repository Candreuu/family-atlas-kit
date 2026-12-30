#!/usr/bin/env python3
"""A local MCP server over standard input and output. It opens no network connection.

It offers what an agent needs while it works. Making a shared copy, building the family page, and deciding
on a relative's words are left to the command line, where the person sees them happen.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas import __version__, audit, cli, connect, coverage, household, names, report, share, worklog  # noqa: E402
from atlas.model import KitError, Workspace  # noqa: E402

S, I = {"type": "string"}, {"type": "integer"}
L = {"type": "array", "items": S}
WS = {"workspace": {**S, "description": "The family folder. Leave out to use ATLAS_WORKSPACE or the current folder."}}
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def ws(a):
    return Workspace(a.get("workspace") or os.environ.get("ATLAS_WORKSPACE") or ".")


def _register(a):
    r = worklog.Register(ws(a), a["name"])
    act = a["action"]
    if act == "start":
        return r.start(a["target"], a["first"], a["last"], a.get("title", ""))
    if act == "look":
        return r.look(a["frame"], a["top"], a.get("bottom"))
    if act == "read":
        return r.mark_read(a["from"], a["to"], a.get("found"))
    return r.status()


def _connect(a):
    w = ws(a)
    return {"questions": connect.questions(w, a.get("record"), a.get("question")), "records_to_read_together": connect.pairs(w, a.get("record"))}


SEARCH = {"person": S, "rule": S, "kind": S, "collection": S, "where": S, "years": {"type": "array", "items": I, "minItems": 2, "maxItems": 2},
          "names": L, "relatives": L, "control": S, "outcome": {"type": "string", "enum": list(worklog.OUTCOMES)}, "result": S, "url": S, "next": S}

# name: (description, properties, required, function, read only)
TOOLS = {
    "atlas_status": ("Where the family research stands: open questions, running passes, stuck lines, requests waiting, last step. Call this first.", {}, [], lambda a: cli.status(ws(a)), True),
    "find_person": ("Find people and their ids by a name, in any spelling.", {"name": S}, ["name"],
                    lambda a: [{"id": i, "name": p["name"], "born": p.get("born"), "died": p.get("died"), "tier": p.get("tier")} for i, p in ws(a).people.items()
                               if names.key(a["name"]) in names.key(p["name"]) or names.match(a["name"], p["name"]) >= 0.6], True),
    "name_variants": ("Every spelling a record could hold for a name, with the reason for each. Call before the first search for a person.",
                      {"name": S, "culture": {**S, "description": "es, pt, ga, or leave out"}, "married": L}, ["name"], lambda a: names.variants(a["name"], a.get("culture", ""), a.get("married")), True),
    "household_searches": ("For a person whose parents are unknown: their age in every childhood census, the household question for each, and the easiest siblings to work through.",
                           {"person": S}, ["person"], lambda a: {**household.age_table(ws(a), a["person"]), "siblings": household.easiest_sibling(ws(a), a["person"])[:8]}, True),
    "record_coverage": ("The records that should exist for one person, and the state of each: found, index only, open, absent, blocked.", {"person": S}, ["person"], lambda a: coverage.expected(ws(a), a["person"]), True),
    "next_records": ("The most useful missing records to look for now, with the reason.", {"person": S, "limit": I}, [], lambda a: {"limits": coverage.limits(ws(a)), "next": coverage.next_cells(ws(a), a.get("person"), a.get("limit", 10))}, True),
    "death_sweep": ("Everyone without a death on file, including people marked living, and the graves to start from.", {}, [], lambda a: coverage.death_sweep(ws(a)), True),
    "test_evidence": ("Test the records on file against every open question and against each other. Call with 'record' after each new find. It reports facts beyond the name and never says two people are the same.",
                      {"record": S, "question": S}, [], _connect, True),
    "audit_tree": ("Find impossible dates, loops, doubles and claims without support.", {}, [], lambda a: {"limits": coverage.limits(ws(a)), "found": audit.audit(ws(a))}, True),
    "log_search": ("Log one search. 'absent' is kept only with years, place, two spellings, a relative and a control name; otherwise it is stored as partial with what is missing.",
                   SEARCH, ["collection", "outcome"], lambda a: worklog.log_search(ws(a), **{k: v for k, v in a.items() if k in SEARCH}), False),
    "start_pass": ("Begin one unit of research with one question. Refuses a third pass by the same method on a line where two in a row moved nothing.",
                   {"line": S, "question": S, "document": S, "held_at": S, "method": S, "untried": L}, ["line", "question", "document", "held_at", "method"],
                   lambda a: worklog.start_pass(ws(a), a["line"], a["question"], a["document"], a["held_at"], a["method"], a.get("untried")), False),
    "end_pass": ("End a pass. Give 'moved' with its record, and the open questions it was tested against; or leave 'moved' out and give 'next'.",
                 {"id": S, "moved": S, "tested": L, "next": S}, ["id"], lambda a: worklog.end_pass(ws(a), a["id"], a.get("moved"), a.get("tested"), a.get("next")), False),
    "register_search": ("Find a surname in ordered scans that have no index. start, then look at each frame it names, then read the run in full.",
                        {"action": {"type": "string", "enum": ["start", "look", "read", "status"]}, "name": S, "target": S, "first": I, "last": I, "title": S, "frame": I, "top": S, "bottom": S, "from": I, "to": I, "found": S},
                        ["action", "name"], _register, False),
    "check_report": ("Check the text of a research report for missing sections, unscoped negatives and certainty without an original.", {"text": S}, ["text"], lambda a: report.check(a["text"]), True),
    "check_before_sharing": ("Look through a file or folder for living people, protected dates, contact details, keys and local paths. Run it on anything that will leave this machine.",
                             {"target": S}, ["target"], lambda a: share.check(ws(a), a["target"]), True),
}


def spec(name):
    d, props, req, _, ro = TOOLS[name]
    own = {} if name in ("name_variants", "check_report") else WS
    return {"name": name, "description": d, "inputSchema": {"type": "object", "properties": {**props, **own}, "required": req, "additionalProperties": False},
            "annotations": {"readOnlyHint": ro, "destructiveHint": False, "openWorldHint": False}}


def validate(name, args):
    s = spec(name)["inputSchema"]
    for k in s["required"]:
        if k not in args:
            raise KitError(f"{name} needs '{k}'.")
    kinds = {"string": str, "integer": int, "array": list}
    for k, v in args.items():
        if k not in s["properties"]:
            raise KitError(f"{name} has no '{k}'. It takes: {', '.join(s['properties'])}")
        want = kinds[s["properties"][k]["type"]]
        if not isinstance(v, want) or isinstance(v, bool):
            raise KitError(f"'{k}' must be of type {s['properties'][k]['type']}.")
        if "enum" in s["properties"][k] and v not in s["properties"][k]["enum"]:
            raise KitError(f"'{k}' must be one of: {', '.join(s['properties'][k]['enum'])}")


def handle(m: dict) -> dict | None:
    if not isinstance(m, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Not a request"}}
    if "id" not in m:
        return None
    method, params = m.get("method"), m.get("params") or {}
    ok = lambda r: {"jsonrpc": "2.0", "id": m["id"], "result": r}  # noqa: E731
    if method == "initialize":
        v = params.get("protocolVersion")
        return ok({"protocolVersion": v if v in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}}, "serverInfo": {"name": "family-atlas", "version": __version__},
                   "instructions": "Local family history tools. Start with atlas_status. After each new record, call test_evidence. A name match is never proof of identity."})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": [spec(n) for n in TOOLS]})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in TOOLS:
            return {"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32602, "message": f"No tool {name}"}}
        try:
            validate(name, args)
            return ok({"content": [{"type": "text", "text": json.dumps(TOOLS[name][3](args), ensure_ascii=False, indent=1)}]})
        except (KitError, OSError, KeyError) as e:
            text = f"Missing: {e}" if isinstance(e, KeyError) else str(e)
            return ok({"content": [{"type": "text", "text": text}], "isError": True})
        except Exception as e:  # one bad record must not end the server
            print(f"{type(e).__name__}: {e}", file=sys.stderr)
            return ok({"content": [{"type": "text", "text": f"Internal fault: {type(e).__name__}: {e}"}], "isError": True})
    return {"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": f"No method {method}"}}


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            out = handle(json.loads(line))
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not JSON"}}
        if out is not None:
            print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
