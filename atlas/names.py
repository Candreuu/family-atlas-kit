"""Every way a clerk could have written a name, and whether two spellings can be one person."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache

from .model import KIT

PARTICLES = {"de", "del", "della", "di", "da", "dos", "das", "do", "la", "las", "los", "le", "van", "von",
             "der", "den", "ter", "ten", "zu", "zur", "af", "y", "st", "saint", "mac", "mc", "o", "ben", "bat"}
SUFFIX = {"jr", "sr", "ii", "iii", "iv"}


@lru_cache(maxsize=100_000)
def plain(s: str) -> str:
    s = s.replace("ß", "ss").replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("Ø", "O") \
         .replace("æ", "ae").replace("Æ", "Ae").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


@lru_cache(maxsize=100_000)
def key(s: str) -> str:
    return re.sub(r"[^a-z]", "", plain(s).lower())


@lru_cache(maxsize=1)
def given_groups() -> list[list[str]]:
    return json.loads((KIT / "knowledge" / "given-names.json").read_text(encoding="utf-8"))["groups"]


@lru_cache(maxsize=4096)
def same_given(a: str) -> frozenset[str]:
    """Other forms of a given name, as keys."""
    k = key(a)
    out = {k}
    for g in given_groups():
        if k in {key(x) for x in g}:
            out |= {key(x) for x in g}
    return frozenset(out)


def is_given(word: str) -> bool:
    return any(key(word) == key(x) for g in given_groups() for x in g)


def split(name: str, culture: str = "") -> dict:
    """Split a full name. 'Surname, Given' and GEDCOM /Surname/ are read as marked."""
    name = re.sub(r"\([^)]*\)|\"[^\"]*\"", " ", name or "").strip()
    slash = re.match(r"^(.*?)/([^/]*)/(.*)$", name)
    if slash:
        given, sur = slash[1].split(), slash[2].split()
    elif "," in name and key(name.split(",")[1]) not in SUFFIX:
        sur, given = (x.split() for x in name.split(",", 1))
    else:
        words = [w for w in name.split() if key(w) not in SUFFIX]
        if len(words) < 2:
            return {"given": words, "surnames": []}
        take = 1
        if culture in ("es", "pt") and len(words) >= 3 and "-" not in words[-1]:
            # 'Rosa María Vidal' has two given names; 'Rosa Vidal Ferrer' has two surnames
            take = 1 if len(words) == 3 and is_given(words[1]) else 2
        cut = len(words) - take
        while cut > 1 and key(words[cut - 1]) in PARTICLES:
            cut -= 1
        given, sur = words[:cut], words[cut:]
    given = [w.strip(",") for w in given if key(w) and key(w) not in SUFFIX]
    # group particles with the word they belong to
    surnames, hold = [], []
    for w in sur:
        for part in (w.split("-") if culture in ("es", "pt") else [w]):
            if key(part) in PARTICLES and part is not sur[-1]:
                hold.append(part)
            elif key(part):
                surnames.append(" ".join([*hold, part]))
                hold = []
    if culture not in ("es", "pt") and len(surnames) > 1:
        surnames = [" ".join(surnames)]
    return {"given": given, "surnames": surnames}


def soundex(surname: str) -> str:
    """American Soundex as the U.S. National Archives describes it: H and W do not separate equal codes."""
    s = key(surname).upper()
    if not s:
        return ""
    codes = {**dict.fromkeys("BFPV", "1"), **dict.fromkeys("CGJKQSXZ", "2"), **dict.fromkeys("DT", "3"),
             "L": "4", **dict.fromkeys("MN", "5"), "R": "6"}
    out, last = s[0], codes.get(s[0], "")
    for c in s[1:]:
        code = codes.get(c, "")
        if code and code != last:
            out += code
        if c not in "HW":
            last = code
    return (out + "000")[:4]


# heard by a clerk who writes it down once
SOUND = [("ph", "f"), ("f", "ph"), ("ck", "k"), ("ck", "ch"), ("k", "c"), ("c", "k"), ("sch", "sh"), ("sch", "s"),
         ("tz", "z"), ("z", "s"), ("s", "z"), ("w", "v"), ("v", "w"), ("v", "b"), ("b", "v"), ("ie", "ei"),
         ("ei", "ie"), ("ei", "i"), ("y", "i"), ("i", "y"), ("ey", "y"), ("oe", "o"), ("ue", "u"), ("ae", "a"),
         ("j", "y"), ("gh", "g"), ("th", "t"), ("dt", "tt"), ("ll", "l"), ("nn", "n"), ("rr", "r"), ("tt", "t"),
         ("ss", "s"), ("ou", "ow"), ("ow", "ou"), ("ea", "ee"), ("er", "ar"), ("qu", "k"), ("x", "j"), ("g", "j")]
# read by an indexer from old handwriting
SHAPE_FIRST = {"S": "L", "L": "S", "T": "F", "F": "T", "J": "I", "I": "J", "K": "R", "R": "K", "H": "K",
               "M": "W", "W": "M", "U": "V", "V": "U", "G": "S", "P": "R", "B": "R", "C": "E", "O": "C", "D": "O"}
SHAPE = [("n", "u"), ("u", "n"), ("rn", "m"), ("m", "rn"), ("a", "o"), ("o", "a"), ("e", "c"), ("cl", "d"),
         ("ss", "fs"), ("l", "t"), ("t", "l"), ("r", "v"), ("h", "k"), ("w", "m"), ("in", "m")]


def _swap(word: str, pairs) -> list[str]:
    low, out = word.lower(), []
    for a, b in pairs:
        i = low.find(a)
        while i >= 0:
            v = low[:i] + b + low[i + len(a):]
            if v != low and len(v) > 2:
                out.append(v[0].upper() + v[1:])
            i = low.find(a, i + 1)
    return list(dict.fromkeys(out))


def variants(name: str, culture: str = "", married: list[str] | None = None, limit: int = 10) -> list[dict]:
    """List what to search, grouped by the reason a record would hold that spelling."""
    n = split(name, culture)
    given, sur = n["given"], n["surnames"]
    out: list[dict] = []
    seen: set[str] = set()

    def add(group, text, why):
        text = " ".join(text.split())
        if text and text.lower() not in seen:
            seen.add(text.lower())
            out.append({"group": group, "search": text, "why": why})

    first = given[0] if given else ""
    whole = " ".join(sur)
    add("as known", f"{first} {whole}", "the name you have")
    if len(given) > 1:
        add("as known", f"{' '.join(given)} {whole}", "with every given name")
    if plain(whole) != whole or plain(first) != first:
        add("spelling", plain(f"{first} {whole}"), "accents dropped by the index")
        umlaut = whole
        for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue")):
            umlaut = umlaut.replace(a, b)
        if umlaut != whole:
            add("spelling", f"{first} {umlaut}", "umlaut written out")
    if len(sur) > 1:
        add("one surname", f"{first} {sur[0]}", "second surname dropped, as U.S. clerks often did")
        add("one surname", f"{first} {sur[-1]}", "last word taken as the surname")
        add("one surname", f"{first} {'-'.join(sur)}", "joined with a hyphen")
    for s in sur:
        words = s.split()
        if len(words) > 1:
            add("particle", f"{first} {words[-1]}", "particle dropped")
            add("particle", f"{first} {''.join(words)}", "particle joined to the name")
        m = re.match(r"^(O'|O’|Mc|Mac|Fitz)(.{3,})$", s)
        if m:
            add("particle", f"{first} {m[2].capitalize()}", f"{m[1]} dropped")
        elif culture == "ga":
            add("particle", f"{first} O'{s}", "O' restored later")
        for a, b in (("ski", "ska"), ("ska", "ski"), ("cki", "cka"), ("cka", "cki"), ("ov", "ova"), ("ova", "ov")):
            if s.lower().endswith(a):
                add("particle", f"{first} {s[:-len(a)]}{b}", "surname ending that follows the person's sex")
                break
    for g in given[1:]:
        if len(key(g)) > 1:
            add("given name", f"{g} {whole}", "middle name used as the first name")
    if first:
        for g in given_groups():
            if key(first) in {key(x) for x in g}:
                for x in g:
                    if key(x) != key(first):
                        add("given name", f"{x} {whole}", f"form of {first}")
        add("initials", f"{first[0]}. {whole}", "first initial only")
        if len(given) > 1:
            add("initials", f"{first} {given[1][0]}. {whole}", "middle initial only")
    for m in married or []:
        ms = split(m, culture)["surnames"] or [m]
        add("married name", f"{first} {ms[0]}", "each married name on its own")
        if sur:
            add("married name", f"{first} {sur[0]} {ms[0]}", "maiden name kept in the middle")
            if culture in ("es", "pt"):
                add("married name", f"{first} {sur[0]} de {ms[0]}", "Spanish married form")
        add("married name", f"Mrs. {' '.join(split(m)['given'][:1])} {ms[0]}", "under the husband's name")
    base = plain(sur[0]).split()[-1] if sur else ""
    if base:
        for v in _swap(base, SOUND)[:limit]:
            add("heard wrong", f"{first} {v}", "written down by ear")
        shapes = []
        if base[0].upper() in SHAPE_FIRST:
            shapes.append(SHAPE_FIRST[base[0].upper()] + base[1:].lower())
        for v in (shapes + _swap(base, SHAPE))[:limit]:
            add("read wrong", f"{first} {v}", "misread from handwriting by an indexer")
        add("surname only", whole, "the given name may be wrong or missing")
    if first:
        add("given name only", first, "with a year and a place, when the surname is mangled")
    return out


def distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


@lru_cache(maxsize=200_000)
def surname_match(a: str, b: str) -> float:
    x, y = key(a.split()[-1]) if a else "", key(b.split()[-1]) if b else ""
    if not x or not y:
        return 0.0
    if x == y or key(a) == key(b):
        return 1.0
    d = distance(x, y)
    if min(len(x), len(y)) >= 4 and (d == 1 or (d == 2 and soundex(x) == soundex(y))):
        return 0.8
    return 0.0


@lru_cache(maxsize=200_000)
def given_match(a: str, b: str) -> float:
    x, y = key(a), key(b)
    if not x or not y:
        return 0.0
    if x == y:
        return 1.0
    if len(x) == 1 or len(y) == 1:
        return 0.5 if x[0] == y[0] else 0.0
    if y in same_given(a):
        return 0.9
    return 0.7 if min(len(x), len(y)) >= 5 and distance(x, y) == 1 else 0.0


@lru_cache(maxsize=200_000)
def match(a: str, b: str, culture: str = "") -> float:
    """0 to 1: can these two written names be one person's? A score is about spelling, never identity."""
    p, q = split(a, culture), split(b, culture)
    if not p["given"] or not q["given"] or not p["surnames"] or not q["surnames"]:
        return 0.0
    s = max(surname_match(x, y) for x in p["surnames"] for y in q["surnames"])
    g = max(given_match(p["given"][0], y) * (1 if i == 0 else 0.85) for i, y in enumerate(q["given"]))
    g = max(g, max(given_match(x, q["given"][0]) * (1 if i == 0 else 0.85) for i, x in enumerate(p["given"])))
    return round(s * g, 3) if s and g else 0.0
