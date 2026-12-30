"""Read and write the common part of GEDCOM 5.5.1 and 7. What is not understood is counted, never dropped silently."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from .model import KitError, Workspace, parse_date

KNOWN = {"NAME", "SEX", "BIRT", "DEAT", "BURI", "CHR", "BAPM", "FAMC", "FAMS", "HUSB", "WIFE", "CHIL", "MARR", "OCCU", "RESI",
         "GIVN", "SURN", "NICK", "NOTE", "CONT", "CONC", "DATE", "PLAC"}


def _tree(text):
    root, stack = [], []
    for n, raw in enumerate(text.splitlines(), 1):
        raw = raw.lstrip("\ufeff").strip()
        if not raw:
            continue
        m = re.match(r"^(\d+)\s+(?:(@[^@]+@)\s+)?(\S+)(?:\s(.*))?$", raw)
        if not m:
            if stack:   # a broken line belongs to the value before it
                stack[-1]["value"] += " " + raw
                continue
            raise KitError(f"Line {n} is not GEDCOM: {raw[:60]!r}")
        node = {"level": int(m[1]), "id": m[2], "tag": m[3].upper(), "value": m[4] or "", "kids": []}
        while stack and stack[-1]["level"] >= node["level"]:
            stack.pop()
        (stack[-1]["kids"] if stack else root).append(node)
        stack.append(node)
    return root


def _kid(node, *tags):
    return next((k for k in node["kids"] if k["tag"] in tags), None)


def _val(node, tag):
    k = node and _kid(node, tag)
    return k["value"].strip() if k else ""


def _long(node) -> str:
    """A value with its continuation lines."""
    out = node["value"]
    for k in node["kids"]:
        out += ("\n" if k["tag"] == "CONT" else "") + k["value"] if k["tag"] in ("CONT", "CONC") else ""
    return out.strip()


def load(path) -> tuple[dict, dict]:
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    top = _tree(text)
    if not top or top[0]["tag"] != "HEAD":
        raise KitError(f"{path} does not start like a GEDCOM file.")
    people, skipped = {}, Counter()
    for n in top:
        if n["tag"] != "INDI":
            continue
        pid = n["id"].strip("@")
        names = [k for k in n["kids"] if k["tag"] == "NAME"]
        p = {"id": pid, "name": re.sub(r"\s+", " ", names[0]["value"].replace("/", " ")).strip() if names else "Unknown",
             "parents": [], "spouses": [], "places": [], "tier": "Hint"}
        if names and "/" in names[0]["value"]:
            p["name_marked"] = names[0]["value"].strip()
        p["aliases"] = [re.sub(r"\s+", " ", k["value"].replace("/", " ")).strip() for k in names[1:]]
        if _val(n, "SEX")[:1] in ("M", "F"):
            p["sex"] = _val(n, "SEX")[0]
        b, d, u = _kid(n, "BIRT"), _kid(n, "DEAT"), _kid(n, "BURI")
        c = _kid(n, "CHR", "BAPM")
        if b:
            p["born"], p["birthplace"] = _val(b, "DATE"), _val(b, "PLAC")
        if c and not p.get("born") and _val(c, "DATE"):
            y = parse_date(_val(c, "DATE"))["year"]
            p["born"] = f"about {y}" if y else ""
            p["baptized"] = _val(c, "DATE")
        if d:
            p["died"], p["deathplace"] = _val(d, "DATE"), _val(d, "PLAC")
            if not p["died"]:
                p["living"] = False
        if u:
            p["buried"] = _val(u, "PLAC") or _val(u, "DATE") or "place not given"
        for k in n["kids"]:
            if k["tag"] == "RESI" and _val(k, "PLAC"):
                y = parse_date(_val(k, "DATE"))["year"]
                p["places"].append({"place": _val(k, "PLAC"), "year": y})
            if k["tag"] == "OCCU" and k["value"]:
                p.setdefault("occupation", k["value"])
            if k["tag"] == "NOTE" and _long(k):
                p.setdefault("notes", []).append(_long(k))
            if k["tag"] not in KNOWN:
                skipped[k["tag"]] += 1
        people[pid] = {k: v for k, v in p.items() if v not in ("", None, []) or k in ("parents", "spouses")}
    for n in top:
        if n["tag"] != "FAM":
            continue
        par = [k["value"].strip("@ ") for k in n["kids"] if k["tag"] in ("HUSB", "WIFE")]
        par = [x for x in par if x in people]
        m = _kid(n, "MARR")
        if len(par) == 2:
            for a, b in (par, par[::-1]):
                s = {"id": b, "married": _val(m, "DATE"), "place": _val(m, "PLAC")}
                people[a]["spouses"].append({k: v for k, v in s.items() if v})
        for k in n["kids"]:
            c = k["value"].strip("@ ")
            if k["tag"] == "CHIL" and c in people:
                people[c]["parents"] += [x for x in par if x not in people[c]["parents"]]
    for n in top:
        if n["tag"] not in ("INDI", "FAM", "HEAD", "TRLR", "SUBM"):
            skipped[n["tag"]] += 1
    return people, dict(skipped)


def _date(v):
    d = parse_date(v)
    if not d["year"]:
        return ""
    mon = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
    s = " ".join(str(x) for x in (d["day"], mon[d["month"] - 1] if d["month"] else None, d["year"]) if x)
    return ("ABT " if d.get("vague") else "") + s


def dump(people: dict[str, dict]) -> str:
    from .names import split
    ids = {pid: f"@I{i}@" for i, pid in enumerate(people, 1)}
    fams: dict[tuple, dict] = {}
    for pid, p in people.items():
        par = tuple(sorted(x for x in p.get("parents", []) if x in people))
        if par:
            fams.setdefault(par[:2], {"kids": []})["kids"].append(pid)
        for s in p.get("spouses", []):
            if s["id"] in people:
                fams.setdefault(tuple(sorted((pid, s["id"]))), {"kids": []}).update(
                    {k: s[k] for k in ("married", "place") if s.get(k)})
    out = ["0 HEAD", "1 SOUR FamilyAtlasKit", "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8"]
    fid = {k: f"@F{i}@" for i, k in enumerate(fams, 1)}
    for pid, p in people.items():
        n = split(p["name"], p.get("culture", ""))
        out += [f"0 {ids[pid]} INDI", f"1 NAME {p.get('name_marked') or ' '.join(n['given']) + ' /' + ' '.join(n['surnames']) + '/'}"]
        if p.get("sex"):
            out.append(f"1 SEX {p['sex']}")
        for tag, d, pl in (("BIRT", "born", "birthplace"), ("DEAT", "died", "deathplace")):
            if p.get(d) or p.get(pl) or (tag == "DEAT" and p.get("living") is False):
                out.append(f"1 {tag}" if p.get(d) or p.get(pl) else f"1 {tag} Y")
                if _date(p.get(d)):
                    out.append(f"2 DATE {_date(p[d])}")
                if p.get(pl):
                    out.append(f"2 PLAC {p[pl]}")
        for k, f in fams.items():
            if pid in f["kids"]:
                out.append(f"1 FAMC {fid[k]}")
            if pid in k:
                out.append(f"1 FAMS {fid[k]}")
    for k, f in fams.items():
        out.append(f"0 {fid[k]} FAM")
        order = sorted(k, key=lambda x: people[x].get("sex") == "F")
        for i, x in enumerate(order):
            sex = people[x].get("sex")
            out.append(f"1 {'WIFE' if sex == 'F' or (not sex and i) else 'HUSB'} {ids[x]}")
        if f.get("married") or f.get("place"):
            out.append("1 MARR")
            if _date(f.get("married")):
                out.append(f"2 DATE {_date(f['married'])}")
            if f.get("place"):
                out.append(f"2 PLAC {f['place']}")
        out += [f"1 CHIL {ids[c]}" for c in f["kids"]]
    return "\n".join([*out, "0 TRLR"]) + "\n"


def import_into(ws: Workspace, path) -> dict:
    if ws.people:
        raise KitError("This workspace already holds people. Import into a new folder and compare, "
                       "so nothing you corrected is overwritten.")
    people, skipped = load(path)
    ws.people = people
    ws.save_family()
    keep = ws.root / "originals" / Path(path).name
    if not keep.exists():
        keep.write_bytes(Path(path).read_bytes())
    return {"people": len(people), "original_kept_at": str(keep.relative_to(ws.root)), "not_imported": skipped,
            "note": "Everyone starts at tier Hint: a tree file is a pointer to records, not a record."}
