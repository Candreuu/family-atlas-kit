# Family Atlas Kit

Skills, tools and methods that turn an AI agent into a careful family historian. It works out which records should exist, searches the household when the person cannot be found, holds every new fact against every open question, and knows when to stop.

Bring your own family. None is included, apart from an invented one to try it on.

- 11 skills, 4 agents and a local MCP server, as a plugin for Claude Code
- One command line, `atlas.py`, for any other agent or for you
- Python 3.10 or newer. Nothing to install, no account, no key. The tools open no network connection, except `companions`, which fetches a project from GitHub when you ask

## Try it in a minute

```bash
git clone https://github.com/Candreuu/family-atlas-kit
cd family-atlas-kit
cp -R examples/marlow ../marlow
python3 atlas.py connect -w ../marlow --question q1
```

Nobody in the Marlow family knows who Ada Brandt's parents were. Her own marriage record has no line for them. The kit finds that the answer is already on file, in two records about other people:

- the marriage certificate of Hilda Brandt, which names both parents. She lived at the same address, and she and her husband were the witnesses when Ada married
- a 1910 census household spelled *Brant*, with an Ada of the right age at the same address

It also finds an Ada Brandt in another town who is nine years too old, and says to set her aside and write down why.

## Install

**Claude Code**

```
/plugin marketplace add Candreuu/family-atlas-kit
/plugin install family-atlas@family-atlas-kit
```

Then say: *Help me start my family history.* While this repository is private, you need to have been invited, and `git` on your computer must be signed in to GitHub.

**Codex, Gemini and other agents.** Clone the repository and open your agent in it. `AGENTS.md` tells it which skill to read for which task. To use only the tools, connect the MCP server: command `python3`, argument `/path/to/family-atlas-kit/atlas/mcp_server.py`.

**No agent.** `python3 atlas.py --help`

## Start with your own family

```bash
python3 atlas.py init ../my-family --title "Our family"
python3 atlas.py init ../my-family --title "Our family" --gedcom ~/Downloads/tree.ged
```

Use one of the two. The second begins with a tree from Ancestry, MyHeritage, Gramps or another program. Your family lives in its own folder, and the kit refuses to put it inside this repository, so it cannot be pushed with the code by accident.

## What it does

| You want to | Skill | Command |
| --- | --- | --- |
| Begin, or bring in a tree | `start-family` | `init`, `status` |
| Work on one question, and stop at the right time | `research-pass` | `pass`, `next` |
| Find parents nobody knows | `find-parents` | `household` |
| Search every spelling, and unindexed microfilm | `search-records` | `names`, `register`, `search` |
| Find answers already in your folder | `connect-evidence` | `connect` |
| Read old handwriting | `read-records` | |
| Tell one John Kelly from another | `prove-identity` | `audit`, `report` |
| Find deaths and missing records | `find-deaths` | `deaths`, `coverage` |
| Sort photos, and collect memories | `family-media` | `media` |
| Order copies, after the free sources | `request-records` | `request` |
| Share without exposing the living | `share-safely` | `share` |

Five ideas do most of the work:

1. **A grid of what should exist.** From places and years, the kit lists the records a person should have left, and picks the most useful gap.
2. **Look for the household.** A child is listed under a parent with a misheard surname. Three first names with the right ages find the family when the surname does not.
3. **New evidence meets old questions.** After each find, the kit compares it with all open questions. It counts facts beyond the name, and does not count copies twice.
4. **"Not found" needs a scope.** Years, place, spellings, a relative, and a control name that the same search does find. Otherwise it is stored as a partial search.
5. **Two flat passes, then a new method.** The kit refuses to start a third pass of the same kind.

## A page for the relatives

`media reel` makes one folder with a page that scrolls like a phone app. On a computer it opens with a double click, without internet, an account or a server. A phone will not open a folder of files as a page, so for phones put the folder on private web hosting with a password. Relatives see one picture at a time, write who is in it and what they remember, and send a small file back. What they say waits for your decision and is kept as testimony, with their name.

## Read more

- [Methods](docs/methods.md): how to get past a dead end
- [Traps](docs/traps.md): how family trees go wrong
- [Archives](knowledge/archives.md): where to look, and which sites want a person and not a program
- [Data format](docs/data-format.md): the plain files your family is kept in
- [Privacy](PRIVACY.md): what leaves your computer
- [Credits](CREDITS.md): the projects this one learned from, and works beside

## What it cannot do

- It does not search the big sites for you. Many forbid programs. It gives you the link and the fields to fill in.
- It compares what is typed into your records, so a record with one name in it hides the rest of the page.
- It never says two people are the same. It shows what fits. You decide.
- The record rules cover parts of the United States, Britain, Ireland, Canada, western Europe, Mexico, Cuba and Venezuela. Each rule in `knowledge/records.json` says where its dates come from, and which are not checked.
- The privacy check reads text. It cannot see who is in a photo.

## License

[MIT](LICENSE). Your family's data is yours, and is not part of this project.
