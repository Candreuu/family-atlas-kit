"""Check a research write-up before anyone relies on it. This reads words; a person still reads the record."""
from __future__ import annotations

import re

SECTIONS = {
    "question": (r"question", "Say in one sentence what you tried to learn, and which document would tell you."),
    "names searched": (r"names? (searched|tried)|spellings?", "List every spelling searched, and those skipped."),
    "relatives searched": (r"relatives?|household|sibling", "Name at least one relative you searched in the same records."),
    "records opened": (r"records? (opened|read)|documents? read", "List what was opened as an image, apart from index entries."),
    "not found": (r"not found|negative|searched without", "Give each negative its collection, place, years and spellings."),
    "conflicts": (r"conflict|contradict|disagree", "State conflicts, or write 'none seen'. Do not pick a winner by preference."),
    "questions tested": (r"questions? tested|tested against", "List the open questions each new fact was tested against."),
    "not searched": (r"not searched|still to search|gaps?", "Name what you did not search."),
    "next": (r"next", "Name the next document and where it is held."),
}
CERTAIN = re.compile(r"\b(prov(?:es?|ed|en)|confirms?|confirmed|verif(?:y|ies|ied)|establish(?:es|ed)|definitely|"
                     r"certainly|undoubtedly|conclusive(?:ly)?|without (?:a )?doubt|exhaustive(?:ly)?)\b", re.I)
NEGATIVE = re.compile(r"\b(not found|no (?:record|trace|entry|entries|match|matches|result|results)\b|nothing found|does not (?:appear|exist))", re.I)
TIER = re.compile(r"\b(Record|Probable|Family|Lead|Hint)\b")
TEMPLATE = """# {title}

## Question

I am trying to learn ... about ... The document that would tell me is ... It is held at ...

## Names searched

Searched:
Skipped, and why:

## Relatives searched

## Records opened

| Record | Seen as | What it says | Tier |
| --- | --- | --- | --- |

## Not found

Collection, place, years, spellings, control:

## Conflicts

## Questions tested

## Not searched

## Next
"""


def check(text: str) -> dict:
    lines = text.splitlines()
    heads = [(i, re.sub(r"^#+\s*", "", x).strip()) for i, x in enumerate(lines) if re.match(r"^#{1,4}\s", x)]
    problems = []
    for name, (pat, fix) in SECTIONS.items():
        at = next((n for n, (_, h) in enumerate(heads) if re.search(pat, h, re.I)), None)
        if at is None:
            problems.append({"line": None, "problem": f"no section on '{name}'", "fix": fix})
            continue
        a = heads[at][0] + 1
        b = heads[at + 1][0] if at + 1 < len(heads) else len(lines)
        body = [x for x in lines[a:b] if not x.rstrip().endswith((":", "..."))]
        table = [i for i, x in enumerate(body) if x.lstrip().startswith("|")]
        body = [x for i, x in enumerate(body) if i not in table[:2]]
        if len(re.findall(r"[^\W_]{2,}", " ".join(body))) < 2:
            problems.append({"line": a, "problem": f"the section on '{name}' is empty", "fix": fix})
    if not TIER.search(text):
        problems.append({"line": None, "problem": "no tier stated", "fix": "Give each claim Record, Probable, Family, Lead or Hint."})
    for i, x in enumerate(lines, 1):
        if x.startswith("#") or x.startswith(">"):
            continue
        for m in CERTAIN.finditer(x):
            if not re.search(r"\b(Record|image|original)\b", x):
                problems.append({"line": i, "problem": f"'{m[0]}' without an original record on the same line",
                                 "fix": "Cite the original there, or write 'suggests' or 'is consistent with'."})
        if NEGATIVE.search(x) and not (re.search(r"\b1[5-9]\d\d\b|\b20\d\d\b", x) and len(x.split()) >= 8):
            problems.append({"line": i, "problem": "a negative without its scope",
                             "fix": "Write the collection, place, years and spellings in the same sentence."})
    return {"ready": not problems, "problems": problems}
