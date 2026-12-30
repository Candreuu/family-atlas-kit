"""Family photos, films and recordings: catalogue them, share a chosen few, and collect what relatives know.

A date inside a file is the camera's or the scanner's claim. A folder name is a hint. A relative's words are
testimony. None of them changes the tree by itself, and nothing here recognises faces.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

from .model import KIT, KitError, Workspace, _read, _write, now, year

KINDS = {**dict.fromkeys((".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp"), "photo"),
         **dict.fromkeys((".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv", ".mpg", ".mpeg"), "film"),
         **dict.fromkeys((".mp3", ".m4a", ".wav", ".ogg", ".aac", ".flac"), "sound")}
SHOWN = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".m4v", ".webm", ".mp3", ".m4a", ".wav", ".ogg"}


def _tiff(data: bytes) -> dict:
    """Read orientation, dates, and whether there is a location, from an EXIF block."""
    out: dict = {}
    if data[:2] not in (b"II", b"MM"):
        return out
    e = "<" if data[:2] == b"II" else ">"

    def ifd(off, depth=0):
        if depth > 3 or off <= 0 or off + 2 > len(data):
            return
        for i in range(struct.unpack_from(e + "H", data, off)[0]):
            at = off + 2 + 12 * i
            if at + 12 > len(data):
                return
            tag, typ, n = struct.unpack_from(e + "HHI", data, at)
            if typ == 2:
                p = at + 8 if n <= 4 else struct.unpack_from(e + "I", data, at + 8)[0]
                val = data[p:p + n].split(b"\0")[0].decode("ascii", "replace")
                if tag == 0x9003:
                    out["taken"] = val
                elif tag == 0x9004:
                    out["digitized"] = val
                elif tag in (0x010F, 0x0110):
                    out["device"] = (out.get("device", "") + " " + val).strip()
            elif tag == 0x0112:
                out["orientation"] = struct.unpack_from(e + "H", data, at + 8)[0]
            elif tag == 0x8769:
                ifd(struct.unpack_from(e + "I", data, at + 8)[0], depth + 1)
            elif tag == 0x8825:
                out["has_location"] = True
    try:
        ifd(struct.unpack_from(e + "I", data, 4)[0])
    except struct.error:
        pass
    return out


def _segments(b: bytes):
    """Yield (marker, start, end) of each JPEG segment before the picture data."""
    i = 2
    while i + 4 <= len(b) and b[i] == 0xFF:
        m = b[i + 1]
        if m == 0xFF:
            i += 1
            continue
        if m == 0xDA:
            yield m, i, len(b)
            return
        n = struct.unpack(">H", b[i + 2:i + 4])[0]
        yield m, i, i + 2 + n
        i += 2 + n


def exif(path: Path) -> dict:
    b = path.read_bytes()
    if b[:2] != b"\xff\xd8":
        return {}
    for m, a, z in _segments(b):
        if m == 0xE1 and b[a + 4:a + 10] == b"Exif\0\0":
            return _tiff(b[a + 10:z])
    return {}


def strip(path: Path, out: Path) -> None:
    """Write a copy without location, device, dates or captions. Only the turn of the picture is kept."""
    b, ext = path.read_bytes(), path.suffix.lower()
    if b[:2] == b"\xff\xd8":
        turn = exif(path).get("orientation", 1)
        new = bytearray(b"\xff\xd8")
        if turn != 1:
            body = b"Exif\0\0MM\0*\0\0\0\x08\0\x01" + struct.pack(">HHIHH", 0x0112, 3, 1, turn, 0) + b"\0\0\0\0"
            new += b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body
        for m, a, z in _segments(b):
            if m == 0xDA:
                # a phone can hide a second picture or a film after the end of the first
                end = b.find(b"\xff\xd9", a)
                new += b[a:end + 2] if end > 0 else b[a:]
                continue
            colour = m == 0xEE or (m == 0xE2 and b[a + 4:a + 15] == b"ICC_PROFILE")
            if (0xE1 <= m <= 0xEF and not colour) or m == 0xFE:
                continue
            new += b[a:z]
        out.write_bytes(bytes(new))
    elif b[:8] == b"\x89PNG\r\n\x1a\n":
        new, i = bytearray(b[:8]), 8
        while i + 8 <= len(b):
            n, t = struct.unpack(">I4s", b[i:i + 8])
            if t not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"):
                new += b[i:i + 12 + n]
            i += 12 + n
            if t == b"IEND":
                break
        out.write_bytes(bytes(new))
    elif ext in (".mp4", ".m4v", ".webm", ".mp3", ".m4a", ".wav", ".ogg", ".webp", ".gif"):
        if ext == ".gif":
            shutil.copyfile(path, out)
            return
        tool = shutil.which("exiftool") if ext == ".webp" else shutil.which("ffmpeg")
        if not tool:
            raise KitError(f"{path.name}: cannot remove its hidden data without {'exiftool' if ext == '.webp' else 'ffmpeg'}. "
                           "Install it, or leave this file out.")
        cmd = ([tool, "-all=", "-o", str(out), str(path)] if ext == ".webp" else
               [tool, "-v", "error", "-y", "-i", str(path), "-map", "0:v?", "-map", "0:a?", "-map_metadata", "-1", "-map_chapters", "-1",
                "-c", "copy", "-fflags", "+bitexact", str(out)])
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not out.exists():
            raise KitError(f"{path.name}: {r.stderr.strip()[:200]}")
    else:
        raise KitError(f"{path.name}: a browser cannot show {ext}. Save a JPEG or MP4 copy, scan again, and share that copy.")


def _hint(path: Path, base: Path) -> int | None:
    for part in reversed(path.relative_to(base).parts):
        m = re.search(r"(?<!\d)(1[89]\d\d|20[0-3]\d)(?!\d)", part)
        if m:
            return int(m[1])
    return None


def catalogue(ws) -> dict:
    return _read(ws.root / "media.json", {"items": {}})


def save(ws, cat):
    _write(ws.root / "media.json", cat)


def scan(ws: Workspace, folder=None) -> dict:
    """Add new files. Files stay where they are and are never changed. Same bytes are one item."""
    base = Path(folder).expanduser().resolve() if folder else ws.root / "media"
    if not base.is_dir():
        raise KitError(f"{base} is not a folder.")
    cat, new, same, gone = catalogue(ws), 0, 0, []
    for f in sorted(base.rglob("*")):
        kind = KINDS.get(f.suffix.lower())
        if not kind or not f.is_file() or f.name.startswith("."):
            continue
        h = hashlib.sha256()
        with f.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        iid, where = h.hexdigest()[:12], str(f)
        if iid in cat["items"]:
            it = cat["items"][iid]
            if where not in it["files"]:
                it["files"].append(where)
                same += 1
            continue
        x = exif(f) if f.suffix.lower() in (".jpg", ".jpeg") else {}
        it = {"id": iid, "sha256": h.hexdigest(), "kind": kind, "files": [where], "people": [], "share": False}
        y = _hint(f, base)
        if y:
            it["year_hint"] = {"year": y, "from": "file or folder name", "tier": "Hint"}
        if x.get("taken"):
            it["file_says"] = {"taken": x["taken"], "device": x.get("device", ""),
                               "note": "a scanner or phone writes the day of the copy, not of the picture"}
        if x.get("has_location"):
            it["has_location"] = True
        cat["items"][iid] = it
        new += 1
    for it in cat["items"].values():
        if not any(Path(f).exists() for f in it["files"]):
            gone.append(it["id"])
    save(ws, cat)
    return {"new": new, "same_bytes_elsewhere": same, "items": len(cat["items"]), "file_missing": gone}


def tag(ws, iid, people=None, when=None, place=None, title=None, share=None, said_by=None) -> dict:
    cat = catalogue(ws)
    hits = [k for k in cat["items"] if k.startswith(iid)]
    if len(hits) != 1:
        raise KitError(f"{iid}: {'no item' if not hits else 'more than one item'} with that id.")
    it = cat["items"][hits[0]]
    for p in people or []:
        ws.person(p)
        if p not in it["people"]:
            it["people"].append(p)
    for k, v in (("when", when), ("place", place), ("title", title), ("said_by", said_by)):
        if v:
            it[k] = v
    if share is not None:
        it["share"] = share
    save(ws, cat)
    return it


def _year(it):
    return year(it.get("when")) or (it.get("year_hint") or {}).get("year")


def reel(ws: Workspace, folder, title=None, allow_living=False) -> dict:
    """Build one folder that opens without a server or an account. Only items marked share go in."""
    out = Path(folder).expanduser().resolve()
    if out.exists() and any(out.iterdir()):
        raise KitError(f"{out} is not empty. Choose a new folder.")
    items = [i for i in catalogue(ws)["items"].values() if i.get("share")]
    if not items:
        raise KitError("Nothing is marked to share. Look at each item first, then: atlas.py media tag ID --share yes")
    with_living = [i["id"] for i in items if any(ws.is_living(p) for p in i["people"])]
    if with_living and not allow_living:
        raise KitError(f"{len(with_living)} shared items are tagged with people who may be living: {', '.join(with_living[:8])}. "
                       "Ask them first. Then add --living-agreed.")
    (out / "files").mkdir(parents=True)
    data, left_out = [], []
    for it in sorted(items, key=lambda i: (_year(i) or 9999, i["id"])):
        src = next((Path(f) for f in it["files"] if Path(f).exists() and Path(f).suffix.lower() in SHOWN), None)
        if not src:
            left_out.append({"id": it["id"], "why": "file missing, or a type a browser cannot show"})
            continue
        name = f"{it['id']}{src.suffix.lower()}"
        try:
            strip(src, out / "files" / name)
        except KitError as e:
            left_out.append({"id": it["id"], "why": str(e)})
            continue
        data.append({"id": it["id"], "kind": it["kind"], "file": f"files/{name}", "title": it.get("title", ""), "year": _year(it),
                     "sure": bool(it.get("when")), "when": it.get("when", ""), "place": it.get("place", ""), "said_by": it.get("said_by", ""),
                     "people": [{"id": p, "name": ws.person(p)["name"]} for p in it["people"]]})
    if not data:
        raise KitError("No shared item could be copied: " + "; ".join(x["why"] for x in left_out))
    name = title or ws.family.get("title") or "Our family"
    page = (KIT / "templates" / "reel.html").read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(name)).replace("__DATA__", json.dumps({"title": name, "items": data}, ensure_ascii=False).replace("<", "\\u003c"))
    (out / "index.html").write_text(page, encoding="utf-8")
    return {"open": str(out / "index.html"), "items": len(data), "left_out": left_out,
            "unnamed": sum(not d["people"] for d in data)}


def receive(ws: Workspace, path) -> dict:
    """Read what a relative sent back. It waits in the inbox as testimony until you decide."""
    try:
        d = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
        notes, who = d["notes"], str(d.get("from") or "").strip()
        assert d.get("format") == "family-atlas-kit/memories" and isinstance(notes, list)
    except (json.JSONDecodeError, KeyError, AssertionError, UnicodeDecodeError, TypeError, AttributeError) as e:
        raise KitError(f"{path} is not a file saved by the family reel.") from e
    if not who:
        raise KitError("The file does not say who it is from. Ask, then add the name in the file under 'from'.")
    known, items = {(m.get("item"), m.get("text"), m.get("from")) for m in ws.log("memories")}, catalogue(ws)["items"]
    added = []
    for n in notes[:2000]:
        if not isinstance(n, dict) or n.get("item") not in items or not str(n.get("text", "")).strip():
            continue
        text = str(n["text"]).strip()[:5000]
        if (n["item"], text, who) in known:
            continue
        added.append(ws.append("memories", {"event": "said", "item": n["item"], "kind": str(n.get("kind", "story"))[:20], "text": text,
                                            "from": who[:200], "written": str(n.get("at", ""))[:40], "tier": "Family"}))
    return {"from": who, "added": len(added), "already_here_or_unusable": len(notes) - len(added)}


def inbox(ws) -> list[dict]:
    done = {m["memory"]: m for m in ws.log("memories") if m["event"] == "decided"}
    return [dict(m, decision=done.get(m["id"], {}).get("decision", "waiting")) for m in ws.log("memories") if m["event"] == "said"]


def decide(ws, mid, decision, note=None) -> dict:
    if decision not in ("keep", "ask", "aside"):
        raise KitError("Choose keep, ask or aside.")
    if mid not in {m["id"] for m in inbox(ws)}:
        raise KitError(f"No memory {mid}")
    return ws.append("memories", {"event": "decided", "memory": mid, "decision": decision, "note": note, "at_time": now()})


def gaps(ws) -> dict:
    items = list(catalogue(ws)["items"].values())
    return {"items": len(items), "nobody_named": [i["id"] for i in items if not i["people"]],
            "no_year": [i["id"] for i in items if not _year(i)],
            "year_is_only_a_hint": [i["id"] for i in items if _year(i) and not i.get("when")],
            "location_inside": [i["id"] for i in items if i.get("has_location")]}
