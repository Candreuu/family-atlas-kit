---
name: find-parents
description: "Break through a genealogy brick wall, above all when someone's parents or maiden name are unknown. Searches the childhood household, siblings, witnesses and neighbours. Use for \"brick wall\", \"who were her parents\", \"maiden name\", \"I can't get further back\"."
---

# Find unknown parents

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

The usual search asks "where is this person?" and fails, because a child is listed under someone else's name and the surname was misheard. Ask instead: **which household had children of these names and ages, in this place, in this year?**

1. `household PERSON`. It gives the age in every childhood census and the question for each, with an age range to allow for errors.
2. **Pick the easiest child, not your ancestor.** The rarest given name wins. A brother called Leopold finds the family that a sister called Mary never will. For the certificates in step 4, `household` ranks the siblings by which of their records may name the parents.
3. **Search by given names, ages, birthplace and parents' birthplace, with the surname left empty** or as a wildcard. Two or three children in the right order with the right gaps are strong. One is not.
4. **Work each sibling's own records.** Marriage, death and Social Security records name parents. Any full sibling answers the question. The youngest often has the best records, because registration improved.
5. **The people around them.** Marriage witnesses, godparents, informants, the next grave, both neighbours on the census page, people from the same village on the same ship. Look each one up as if they were family.
6. **The address.** Collect every address with its year. Then search the address, not the name: directories, census, draft cards, naturalization, newspapers.
7. **The mother's second name.** A widow remarried; the children are listed under the stepfather's surname in one census and their own in the next. Search the children's given names under every surname.
8. **The full original.** Indexes leave out most of what a document says. A marriage certificate, a church register's margin, a probate file or a naturalization petition may name what the index does not.
9. **DNA** can point to a line when paper ends. It is the person's choice, and it involves relatives who did not choose. See KIT/docs/methods.md.

After each record: `connect --record ID`.

**Before you accept a family**, try to break it. Can the child be found somewhere else in the same year? Did this child die young? Is there a second couple of the same names in town? `connect` marks people whose age does not fit as namesakes. Write down why you set them aside.

A household before 1880 in the U.S. census does not state how people are related. Two adults and children are not shown to be parents and children by that page alone.
