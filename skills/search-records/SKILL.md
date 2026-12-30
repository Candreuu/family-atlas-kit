---
name: search-records
description: "Search genealogy databases, newspapers and unindexed scans properly, and log what was not found. Covers name variants, wildcards, controls, page-by-page registers and halving a microfilm. Use before any lookup for a person, or when a search comes back empty."
---

# Search so that "not found" means something

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

**Before the first search:** `names "Full Name" --married "Husband"` with `--culture es`, `pt` or `ga` where it fits. It groups spellings by the reason a record would have them: heard wrong, read wrong, translated, married, shortened. `coverage PERSON` lists which records should exist.

**Order of attack**
1. Exact name, wide years, no place. See how common the name is.
2. Few fields, then add one at a time. Every extra field can hide the right record.
3. Wildcards on the letters that go wrong. Check how each site does them.
4. No surname: given name, birth year, birthplace, a relative.
5. A relative in the same collection.
6. The same record on another site. Each site made its own index, with its own mistakes.
7. The pages without the index.

**A negative needs five things:** the collection with its years and place, at least two spellings, a relative, and a *control*, which is a name you know is in that collection and that the same search does find. Without a control, you may be testing a broken search. `search log ... --outcome absent` stores it as partial if anything is missing. A page that failed, a CAPTCHA or a login wall is `blocked`. It says nothing about the family.

**Scans in order, no index.** Do not read 900 frames. `register start ROLL --target SURNAME --first 1 --last 900`. Open the frame it names, enter the first and last name with `register look`, repeat. Six to ten looks reach the right run. Then read every frame of that run. Sampled frames alone never support "not there". Soundex rolls are ordered by code, then by given name: `register` works on surnames, so use it on alphabetical rolls.

**Newspapers.** Search the street address, the employer, the lodge and "Mrs." with the husband's name. Search the week after the death, and each anniversary. OCR breaks names at line ends, so search half a name with a second word near it.

**Where to search:** KIT/knowledge/archives.md, by country, with a note on which sites refuse programs. A site that refuses programs is searched by the person. Give them a link and the exact fields to fill. Never work around a block, a login or a CAPTCHA.

**Free before paid.** Check public library access, a FamilySearch centre and the state archive before anyone pays for a subscription.
