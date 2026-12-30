---
name: prove-identity
description: "Decide whether two records are about the same person, resolve conflicting dates or parents, and write a sourced conclusion. Use for \"is this my ancestor\", \"are these the same person\", \"which birth date is right\", \"check my tree\", or reviewing an imported or online tree."
---

# Same person, or same name?

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

**Start from "different people"** and let the evidence move you.

1. **List every candidate** of that name in the area and period, not only the convenient one. Give each a line: age, place, spouse, children, occupation, address, last seen.
2. **Try to separate them.** Two records on one day in two places, two wives alive at once, a death before a later signature. One hard contradiction ends the match.
3. **Join on two independent facts beyond the name.** Age, parent, spouse, place, occupation, address, signature, witness. Independent means that they do not come from the same informant or from each other.
4. **Weigh the source of each fact.** Who said it, how did they know, how long after? A death certificate is good for the death and weak for the birth, because the person who knew was dead.
5. **Conflicts stay visible.** Never average or choose by preference. List each value with its record. Explain the difference if you can, and name the document that would settle it.
6. **Write why** in `reasoning`. If you cannot write it in three sentences, the tier is Lead.

| Tier | Needs |
| --- | --- |
| Record | the original was read, and the identity holds by the test above |
| Probable | two or more independent facts, no contradiction, reasoning written |
| Family | a relative said so; name them |
| Lead, Hint | an index, a tree, an idea |

**A whole tree:** `audit`. It finds impossible ages, loops, doubles, and claims without support. For an imported tree, take one parent link at a time and ask which record says so. The first link without an answer is where the tree ends for now.

**Stop signs.** An ordinary family traced far before parish registers begin. A line that reaches royalty, a coat of arms or a biblical name. Ten online trees that agree and cite one another. A birthplace given only as a country. A child born after the mother turned 55. In each case, stop and ask for the document.

**A conclusion** goes into a report: `report new`, `report check`. Then someone else tries to break it. Use the `auditor` agent or a person, and give them the claim and records without your argument.
