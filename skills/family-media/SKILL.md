---
name: family-media
description: "Organise family photos, home videos and recordings, find out who is in them, and make a private scrolling page where relatives add names and memories. Use for \"sort these photos\", \"who is in this picture\", \"share the family videos\", \"collect memories from relatives\"."
---

# Family photos, films and memories

Commands below are run as `python3 "KIT/atlas.py" COMMAND -w FAMILY`. KIT is the folder two levels above this file (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). FAMILY is the person's own folder, outside the kit. If the `family-atlas` MCP tools are loaded, they do the same work.

The people who can name the faces are old, and they will not learn software. Give them one page they can scroll with a thumb.

1. `media scan FOLDER`. It catalogues files by content, notes exact copies, and reads the camera date. It changes nothing. A scan's date is the day of scanning, not the day of the picture.
2. `media tag ID --people "ada; frank" --when "summer 1948" --place "..." --said-by "..."` for what is known. The back of the photo is part of the photo: scan it too.
3. `media tag ID --share yes` for each item that may be shown. The default is no.
4. `media reel ../family-reel`. This makes a folder with one page that works offline. Living people are kept out unless you add `--living-agreed`, and that is only for when they have agreed. Metadata such as GPS is taken out of JPEG copies. Read what the command says about other file types.
5. **The person sends it** the way they choose. A computer opens `index.html` from the folder, or from a ZIP once it is unpacked. A phone needs it on private, password-protected hosting, which the person sets up. Relatives scroll, write who is there and what they remember, and press the button to save a small file, which they send back.
6. `media receive FILE`, then `media inbox`. Nothing goes into the tree by itself. Go through it with the person: `media decide ID keep`, `ask` or `aside`.

**A memory is testimony.** Tier Family, with the name of who said it, in their words. Where it disagrees with a record, keep both and say so.

**Dating a picture without guessing:** the photographer's name and address against city directories, the card mount, the car's model year, a street sign, the age of a child whose birth is known. Give a range and the reason.

**Do not name a face yourself.** Ask relatives. Do not send family pictures to a face-search service. Keep restored or coloured copies apart from the original, and label them: a restoration invents detail.

**Films and tapes:** copy the oldest carriers first, keep the original file, and transcribe the voices with times. The names said behind the camera are the best captions there are.
