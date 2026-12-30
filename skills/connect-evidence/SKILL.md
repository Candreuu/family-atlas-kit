---
name: connect-evidence
description: "Test records already on file against every open question and against each other, to find answers nobody noticed. Use after every new record, when research feels stuck, or for \"did we miss anything\", \"does this connect\", \"is the answer already here\"."
---

# Is the answer already in the folder?

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

A sister's marriage certificate names the parents. It was filed under the sister, and nobody held it against the open question. Checking that is dull work that people skip, and it needs no new search.

- After each new record: `connect --record ID`.
- When stuck: `connect`. It also lists people named in your records whom nobody has followed up.
- For one problem: `connect --question ID`.

**Read the result with care**

- It counts facts *beyond* the name. No fact is not evidence. One is a lead. Two or more mean: open both originals and read them together.
- "May be a brother or sister" is often the best line, because `would_name` then shows the parents.
- A namesake is set aside because the age does not fit. Write down why, or the next person will find them again.
- A tree or a memory is only a pointer to a record.
- A copy and its original are one piece of evidence. Mark this with `copy_of`. Ten trees that copied one another are one tree.
- Matching days a few years apart are a curiosity. The tool says so.

**Then think past the tool.** For each pair, ask:
1. Who gave this information, and were they there?
2. Do the two records share a source? A gravestone and an obituary may both rest on one nephew.
3. What else must be true if this is right? Name one record that should exist, and look for it.
4. What would show that it is wrong? Look for that too.

The tool compares only what is typed in. A record with one name in its `people` list hides everyone else on the page, so enter witnesses, informants, neighbours and addresses.

It never says that two people are the same. You decide, with the prove-identity skill.
