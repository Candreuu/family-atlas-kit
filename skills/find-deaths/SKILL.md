---
name: find-deaths
description: "Find death dates, burials and obituaries, and check whether people marked as living or unknown have died. Also shows which records should exist for each person. Use for \"when did she die\", \"where is he buried\", \"what records are missing\"."
---

# Deaths, burials, and the missing records

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

A death makes the best paper trail: certificate, burial, notice, probate. It may name parents, birthplace and children. Yet trees are full of people born in 1890 and shown as living, because nobody went back.

1. `deaths` lists everyone without a death on file, also those marked living, with graves to start from. The living flag is a claim like any other.
2. **Search women under each married name**, in the order of the marriages, then under the maiden name. A widow may be buried under the first husband's name.
3. **Begin at a known grave.** Ask who else is in the plot, who bought it and who paid for care. The cemetery office's plot card may list people without a stone. Then the graves next to it.
4. **Notices.** Search the children and siblings as survivors. "Survived by" gives married names and towns. No notice for her? Try her husband's, her brother's, her daughter's.
5. **Probate**, also where there was no will. The petition may list all heirs with addresses, including the ones the family stopped mentioning.
6. **Bracket it.** The last record alive and the first record as "widow", "late" or "estate of" give a range. Search only that range.
7. Log it: `search log --kind death ...`.

**Careful with the living.** If a search shows that someone is alive, stop there. Do not collect their address, phone or relatives. Do not tell a family about a recent death from a web page. Give the person the source and let them decide.

**What else is missing?** `coverage PERSON` compares the records that should exist, by place and year, with those on file. `next` picks the most useful gaps in the tree and says why. Rules with "dates not checked" are from general knowledge, so confirm them first.
