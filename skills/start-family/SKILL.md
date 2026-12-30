---
name: start-family
description: "Start a family history folder, import a GEDCOM file, or interview someone about what they know. Use for \"I want to research my family\", \"build my family tree\", \"import my Ancestry tree\", or any first session without a family.json."
---

# Start a family

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

1. **Look for what exists.** If the folder has a `family.json`, run `status` and go on from there. Never start a second one.
2. **Make the folder** outside the kit: `init ../my-family --title "..."`. With a tree file, add `--gedcom FILE`. Imported people start at tier Hint. That is correct: a tree is a list of claims.
3. **Ask six things**, in one message, and let the person answer as roughly as they like:
   - Who is the starting person, and what do you most want to know?
   - Parents and grandparents: names, also maiden names and nicknames, rough years, places.
   - What is the family story that nobody has checked?
   - Who is the oldest relative who still remembers, and is there a box of papers or photos?
   - Religion, language, and the place name as the family says it.
   - Which records or sites do you already have access to?
4. **Write down the answers** in `family.json` (fields: KIT/docs/data-format.md) at tier Family, with who said it. Keep their exact wording of stories and place names in `reasoning`. A place name said wrong at home is still a clue to its sound.
5. **Give everyone a birth year**, even "about 1890". Without years the kit treats people as living and can work out almost nothing. `status` says how many are missing.
6. **Turn gaps into questions:** `question add PERSON "Who were ...?" --document "the marriage certificate, which names both parents"`.
7. Run `audit`, `deaths`, then `next`. Tell the person the first three records to find and why.

**Talk to the oldest relative first.** An archive will still be there next year. Offer a short list of questions to take to them: names of aunts and cousins at weddings, who lived upstairs, where people are buried, who wrote letters from abroad. Record the talk only with their consent.
