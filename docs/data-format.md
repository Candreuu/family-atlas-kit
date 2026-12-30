# Data format

A family folder is plain text. Any editor or agent can read it, and it will still open in thirty years.

| File | Holds |
| --- | --- |
| `family.json` | people and the links between them |
| `records/ID.json` | one file for each record |
| `questions.json` | what is not known yet |
| `log/searches.jsonl`, `passes.jsonl`, `requests.jsonl`, `memories.jsonl` | what was done. Lines are added, never changed |
| `log/registers/` | where you are in an unindexed roll |
| `media.json` | the catalogue of photos and films |
| `originals/`, `media/`, `reports/` | your files |

## A person

```json
"ada": {
  "id": "ada",
  "name": "Ada Brandt",
  "aliases": ["Adelheid Brandt"],
  "sex": "F",
  "born": "about 1903",
  "birthplace": "Dubuque, Iowa, USA",
  "died": "1988-03-04",
  "deathplace": "Dubuque, Iowa, USA",
  "buried": "Mount Calvary, Dubuque",
  "parents": ["otto", "lena"],
  "parents_basis": "marriage certificate of her sister Hilda, 1922",
  "spouses": [{"id": "frank", "married": "1926-06-12", "place": "Dubuque, Iowa, USA"}],
  "places": [{"place": "Chicago, Illinois, USA", "from": 1927, "to": 1931}],
  "tier": "Probable",
  "reasoning": "Her witnesses in 1926, Hilda and Emil Sorg, had married from the same address in 1922. Age fits the 1910 household."
}
```

Only `id` and `name` are required. Use the name at birth, and put others in `aliases`. Write dates as `1903`, `1903-05`, `1903-05-14`, `14 May 1903` or `about 1903`. `about` and similar words count as inexact. Write the country in each place: "Georgia" may be a state or a country.

- `tier`: Record, Probable, Family, Lead or Hint. See the prove-identity skill.
- `living`: `false` when you know a person has died but not when. Leave it out if you do not know. Unknown counts as living.
- `culture`: `es`, `pt` or `ga`, for double surnames and Irish prefixes.
- `protect`: `true` shares only years, whatever the date of death.

## A record

```json
{
  "id": "hilda-marriage-1922",
  "title": "Marriage certificate, Emil Sorg and Hilda Brandt",
  "kind": "marriage",
  "date": "1922-09-05",
  "place": "Dubuque, Iowa, USA",
  "seen": "image",
  "url": "", "citation": "", "sha256": "",
  "people": [
    {"name": "Emil Sorg", "role": "groom", "age": 25, "person": "emil"},
    {"name": "Hilda Brandt", "role": "bride", "age": 22, "person": "hilda"},
    {"name": "Otto Brandt", "role": "father"},
    {"name": "Lena Fuchs", "role": "mother"}
  ],
  "addresses": ["418 Garfield Ave."],
  "text": "Transcription, as written."
}
```

- `kind`: birth, baptism, marriage, death, burial, census, military, immigration, probate, notice and so on. The kinds in `knowledge/records.json` are the ones the coverage grid can match.
- `rule`: optional id of the coverage rule that this record satisfies, when the kind is not enough.
- `seen`: `image`, `transcript`, `index`, `tree` or `memory`. Be honest here: the tools lean on it.
- `people`: **everyone on the page**. Set `person` only when the identity holds. A name without `person` is a clue waiting to be used.
- `role`: head, father, mother, wife, husband, son, daughter, bride, groom, deceased, witness, informant, godparent, neighbour.
- `copy_of`: the id of the record this one was copied from. The two then count as one piece of evidence.
- `dates`: other dates in the text, as `{"date": "1899-02-03", "what": "arrival in the U.S."}`.

## GEDCOM

`init --gedcom` reads GEDCOM 5.5.1 and 7 text files. It takes names, sex, births, deaths, burials, marriages, places, notes and family links, starts everyone at tier Hint, and tells you what it left out. `export` writes 5.5.1.
