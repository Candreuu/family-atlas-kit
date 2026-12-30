---
name: research-pass
description: "Run one focused unit of genealogy research with a clear question, logged searches and a definite end. Use for \"keep researching\", \"find out about my great-grandfather\", \"work on this line\", or any open-ended family history request with an existing family folder."
---

# One research pass

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

A pass has one question. It ends when something moved, or when you can say exactly what to try next.

1. `status`. Finish or end any running pass first.
2. **Choose.** Take the person's request, or `next`. Say in one line: the question, the document that would answer it, who holds it, the method. Then `pass start LINE --question ... --document ... --held-at ... --method ...`.
3. **Read before you search.** Open the records already on file for this person and their siblings. `connect --question ID` first. Many answers are already in the folder.
4. **Search** with the search-records skill. For unknown parents use find-parents. Log every search, also the empty ones: `search log`.
5. **Open the record itself.** An index entry tells you where to look. Save the image in `originals/`, then write `records/ID.json` with everyone on the page: witnesses, informant, neighbours, godparents, address.
6. **Test it:** `connect --record ID`. This compares the new record with every open question and every other record. Do it before you write anything up.
7. **Change the tree** only as far as the evidence goes (prove-identity skill). Keep the old value and mark it replaced.
8. `pass end ID --moved "..., from record X" --tested "q1, q3"`, or `pass end ID --next "..."`.

**Stop rule.** Two passes on a line that moved nothing mean the method is wrong. List three methods not tried and take the cheapest. Changes that often work: a sibling in place of the ancestor, the whole address, the death in place of the birth, the witnesses, another jurisdiction, page-by-page reading in place of the index.

**Report** in this order: what we now know and from which record; what we do not know; what the person must do (sign in, order, ask a relative); the next pass. Use `report new` for anything someone will rely on, and `report check` before you hand it over.

**Large jobs.** Split by family line, never by theory about one person: several agents arguing over one identity produce a confident error. Agents in this kit: `scout` finds, `reader` transcribes, `connector` tests, `auditor` checks. Whoever found a claim does not verify it. Start agents only if the person wants that.
