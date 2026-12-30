---
name: share-safely
description: "Check and prepare family history for sharing without exposing living relatives, addresses or private notes. Use before publishing a tree, sending a GEDCOM, making a website, or pushing any family folder to GitHub."
---

# Share without exposing the living

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

1. `share make ../shared` writes a new copy. Living people, and people whose status is unknown, become "Living relative". For deaths in the last ten years, only years are kept. Notes, records, searches and pictures stay behind.
2. `share check FOLDER` on **anything** that will leave the machine, also a website made with another tool. It looks for living people by name, protected dates, email addresses, phone numbers, keys and local paths. Add `--words private.txt` with your own list. Keep that list outside the folder you share.
3. **Look at what it cannot read**: pictures, audio, PDF, nicknames. It lists the files it did not read.
4. **Check the story, too.** "Her three children in Leeds" can identify the living without naming them. Also look for adoption, unknown fathers, illness, prison and immigration status. True is not the same as yours to tell.
5. **Git keeps history.** A file removed in the last commit is still in the older ones. If private data was ever committed, share a fresh copy and not that repository.
6. Show the person the result, and let them publish it. Do not publish for them.

`export` writes everything, living people included. It is for a backup or for moving to another program, not for sharing.

**For a website**, give the shared `family.ged` to a site builder such as ourfamily.md (`companions`). Then run `share check` again on what it built.

**Asked to take something down by a relative?** Do it first and discuss later.
