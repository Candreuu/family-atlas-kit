---
name: request-records
description: "Decide which certificates or files are worth ordering, check free sources first, draft the request letter and track replies. Use for \"should I order this certificate\", \"write to the archive\", \"how do I get the naturalization file\"."
---

# Order a copy, once the free records are used up

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

1. **What does it settle?** Name the open question. If two records could settle it, order the one that names more people.
2. **Free first.** Look for the same event in church registers, newspapers, FamilySearch images, state archives, a sibling's record. `request add` asks what you checked, and refuses an empty answer.
3. **Right office, right form.** City, county and state may each hold a copy, and the copies differ. Ask for the *full* or *long form* copy or the image of the register. A short extract may leave out the parents. Look up the current fee, form and access rule on the office's own page the same day, and note the date. Do not quote these from memory.
4. **Who may ask?** Many offices give recent records only to close relatives and want proof. Work out the chain of papers before you order.
5. **Draft it short:** one person, one event, names and spellings, year range, place, parents if known, what copy, "please tell me the cost first", "if you find nothing, please say which years and indexes were searched".
6. `request add "..." --office "..." --settles "..." --free-checked "..."`. The person sends and pays: they decide, sign and enter their own details. Then `request sent ID`. `status` shows how long each has waited.
7. **A reply of "no record" is a search.** Log it with the years and spellings the office used.

**Three orders often worth their price** (check that they exist for your place and year): the full marriage file with its application, the naturalization petition with its witnesses, and the probate petition with all heirs.

**Letters to relatives and strangers**: say who you are and how you may be related, ask one question that is easy to answer, offer a copy of what you found, and accept silence. The person sends these, never you.
