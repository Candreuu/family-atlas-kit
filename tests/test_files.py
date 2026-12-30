import json
import struct
import subprocess
import sys
from pathlib import Path

from tests.base import KIT, Case
from atlas import gedcom, media, share
from atlas.model import KitError, Workspace, init

GED = """0 HEAD
1 GEDC
2 VERS 5.5.1
0 @I1@ INDI
1 NAME Ada /Brandt/
1 SEX F
1 BIRT
2 DATE ABT 1903
2 PLAC Dubuque, Iowa, USA
1 DEAT Y
1 NOTE first line
2 CONT second line
1 _ODD x
0 @I2@ INDI
1 NAME Otto /Brandt/
1 SEX M
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
0 TRLR
"""


def exif_block(turn=6):
    entries = [struct.pack(">HHIHH", 0x0112, 3, 1, turn, 0), struct.pack(">HHII", 0x8825, 4, 1, 60)]
    return b"Exif\0\0MM\0*\0\0\0\x08" + struct.pack(">H", len(entries)) + b"".join(entries) + b"\0" * 60 + b"SECRETPLACE"


def seg(m, body):
    return bytes([0xFF, m]) + struct.pack(">H", len(body) + 2) + body


def jpeg(extra=b""):
    return (b"\xff\xd8" + seg(0xE0, b"JFIF\0\1\1\0\0\1\0\1\0\0") + seg(0xE1, exif_block()) + seg(0xE2, b"ICC_PROFILE\0\1\1colour")
            + seg(0xE2, b"MPF\0SECRETINDEX") + seg(0xED, b"SECRETCAPTION") + seg(0xFE, b"SECRETCOMMENT") + seg(0xDA, b"\1\1\0\0?\0")
            + b"picture\xff\x00data\xff\xd9" + extra)


class Gedcom(Case):
    def load(self, text, enc="utf-8"):
        f = self.tmp / "t.ged"
        f.write_bytes(text.encode(enc))
        return f, gedcom.load(f)

    def test_read(self):
        _, (p, skipped) = self.load(GED)
        a = p["I1"]
        self.assertEqual((a["name"], a["born"], a["parents"], a["living"], a["tier"]), ("Ada Brandt", "ABT 1903", ["I2"], False, "Hint"))
        self.assertEqual(a["notes"], ["first line\nsecond line"])
        self.assertEqual(skipped, {"_ODD": 1})

    def test_encodings(self):
        for enc in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
            _, (p, _) = self.load(GED.replace("Otto", "J\u00f6rg"), enc)
            self.assertEqual(p["I2"]["name"], "J\u00f6rg Brandt", enc)

    def test_round_trip(self):
        _, (p, _) = self.load(GED)
        f = self.tmp / "out.ged"
        f.write_text(gedcom.dump(p), encoding="utf-8")
        q, _ = gedcom.load(f)
        by = {x["name"]: x for x in q.values()}
        self.assertEqual(len(q), 2)
        self.assertEqual(by["Ada Brandt"]["parents"], [by["Otto Brandt"]["id"]])
        self.assertIs(by["Ada Brandt"]["living"], False)

    def test_import_never_overwrites(self):
        f, _ = self.load(GED)
        with self.assertRaises(KitError):
            gedcom.import_into(self.marlow(), f)
        with self.assertRaises(KitError):
            self.load("not a tree")


class Share(Case):
    def test_the_copy_hides_the_living(self):
        ws = self.marlow()
        out = share.make(ws, self.tmp / "shared")
        text = "".join(f.read_text(encoding="utf-8") for f in (self.tmp / "shared").iterdir())
        self.assertNotIn("Ellen", text)
        self.assertNotIn("1958", text)
        self.assertIn("Living relative", text)
        self.assertTrue(out["check"]["clean"], out["check"])

    def test_unknown_counts_as_living_and_recent_deaths_keep_the_year(self):
        ws = self.family({"a": {"name": "Una Known", "notes": ["private"]}, "b": {"name": "Rae Cent", "born": "1940-02-03", "died": "2024-05-06"}})
        share.make(ws, self.tmp / "s")
        p = json.loads((self.tmp / "s" / "family.json").read_text(encoding="utf-8"))["people"]
        self.assertEqual(p["a"]["name"], "Living relative")
        self.assertEqual((p["b"]["born"], p["b"]["died"]), ("1940", "2024"))
        self.assertNotIn("private", str(p))

    def test_the_check_finds_leaks(self):
        ws, f = self.marlow(), self.tmp / "page.html"
        for bad in ("Ellen Marlow lives here", "born 2 May 1958", "write to someone" + "@family-mail.net", "call 212-555" + "-0147", "/Users" + "/someone/x", "token ghp_" + "a" * 30):
            f.write_text(bad, encoding="utf-8")
            self.assertFalse(share.check(ws, f)["clean"], bad)
        for fine in ("Peter Marlow, 1929 to 2001", "npx thing@0.6.0", "a@example.com"):
            f.write_text(fine, encoding="utf-8")
            self.assertTrue(share.check(ws, f)["clean"], fine)
        f.write_text("The Zebulon house", encoding="utf-8")
        self.assertFalse(share.check(None, f, ["zebulon"])["clean"])
        long = [f"word{i}" for i in range(700)]
        self.assertTrue(share.check(None, f, long)["clean"])
        self.assertEqual(share.check(None, f, [*long, "Zebulon"])["total"], 1)

    def test_the_kit_itself_is_clean(self):
        r = share.check(None, KIT)
        self.assertTrue(r["clean"], r["found"])


class Media(Case):
    def test_strip_keeps_the_picture_and_the_turn_only(self):
        a, b = self.tmp / "a.jpg", self.tmp / "b.jpg"
        a.write_bytes(jpeg(extra=jpeg() + b"SECRETFILM"))
        self.assertTrue(media.exif(a)["has_location"])
        media.strip(a, b)
        new = b.read_bytes()
        self.assertNotIn(b"SECRET", new)
        self.assertIn(b"ICC_PROFILE", new)
        self.assertTrue(new.endswith(b"picture\xff\x00data\xff\xd9"))
        self.assertEqual(media.exif(b), {"orientation": 6})

    def reel(self, ws, **k):
        return media.reel(ws, self.tmp / f"reel{len(list(self.tmp.iterdir()))}", **k)

    def test_reel_and_memories(self):
        ws = self.marlow()
        (ws.root / "media" / "1948").mkdir(parents=True)
        pic = ws.root / "media" / "1948" / "x.jpg"
        pic.write_bytes(jpeg())
        before = pic.read_bytes()
        self.assertEqual(media.scan(ws)["new"], 1)
        self.assertEqual(media.scan(ws)["new"], 0)
        iid = next(iter(media.catalogue(ws)["items"]))
        self.assertEqual(media.catalogue(ws)["items"][iid]["year_hint"]["year"], 1948)
        with self.assertRaisesRegex(KitError, "marked to share"):
            self.reel(ws)
        media.tag(ws, iid, ["ellen"], title="</script><script>alert(1)</script>", share=True)
        with self.assertRaisesRegex(KitError, "living"):
            self.reel(ws)
        page = Path(self.reel(ws, allow_living=True)["open"]).read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", page)
        self.assertEqual(pic.read_bytes(), before)
        f = self.tmp / "back.json"
        note = {"format": "family-atlas-kit/memories", "from": "Cousin May", "notes": [{"item": iid, "kind": "story", "text": "That is the lake."}, {"item": "zzz", "text": "x"}]}
        f.write_text(json.dumps(note), encoding="utf-8")
        self.assertEqual(media.receive(ws, f)["added"], 1)
        self.assertEqual(media.receive(ws, f)["added"], 0)
        m = media.inbox(ws)[0]
        self.assertEqual((m["from"], m["tier"], m["decision"]), ("Cousin May", "Family", "waiting"))
        media.decide(ws, m["id"], "keep")
        self.assertEqual(media.inbox(ws)[0]["decision"], "keep")
        f.write_text("[]", encoding="utf-8")
        with self.assertRaises(KitError):
            media.receive(ws, f)


class Programs(Case):
    def run_cli(self, *a):
        return subprocess.run([sys.executable, str(KIT / "atlas.py"), *map(str, a)], capture_output=True, text=True, encoding="utf-8", env=self.env(), cwd=self.tmp)

    @staticmethod
    def env():
        import os
        return {**os.environ, "PYTHONIOENCODING": "utf-8"}

    def test_every_reading_command(self):
        ws = self.marlow()
        for c in (["status"], ["people"], ["people", "brant"], ["records"], ["household", "ada"], ["coverage", "ada"], ["next"], ["deaths"], ["connect"],
                  ["audit"], ["question", "list"], ["search", "list"], ["pass", "list"], ["request", "list"], ["media", "gaps"], ["media", "inbox"]):
            for extra in ([], ["--json"]):
                r = self.run_cli(*c, "-w", ws.root, *extra)
                self.assertEqual(r.returncode, 0, (c, r.stderr))
                if extra:
                    json.loads(r.stdout)

    def test_exit_codes(self):
        self.assertEqual(self.run_cli("status").returncode, 2)
        f = self.tmp / "r.md"
        f.write_text("# x", encoding="utf-8")
        self.assertEqual(self.run_cli("report", "check", f).returncode, 1)

    def test_start_a_family(self):
        (self.tmp / "t.ged").write_text(GED, encoding="utf-8")
        r = self.run_cli("init", self.tmp / "fam", "--gedcom", self.tmp / "t.ged", "--json")
        self.assertEqual(json.loads(r.stdout)["people"], 2, r.stderr)
        rules = (self.tmp / "fam" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(str(KIT), rules)
        self.assertNotIn("{kit}", rules)
        self.assertEqual(len(Workspace(self.tmp / "fam").people), 2)
        with self.assertRaises(KitError):
            init(self.tmp / "fam")

    def test_mcp(self):
        ws = self.marlow()
        calls = [{"method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "tools/list"},
                 {"method": "tools/call", "params": {"name": "test_evidence", "arguments": {"workspace": str(ws.root), "question": "q1"}}},
                 {"method": "tools/call", "params": {"name": "next_records", "arguments": {"workspace": str(ws.root)}}},
                 {"method": "tools/call", "params": {"name": "find_person", "arguments": {}}},
                 {"method": "tools/call", "params": {"name": "nope"}}, {"method": "nope"}]
        lines = [json.dumps({"jsonrpc": "2.0", "id": i, **c}) for i, c in enumerate(calls)]
        lines.insert(1, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        r = subprocess.run([sys.executable, str(KIT / "atlas" / "mcp_server.py")], input="\n".join([*lines, "junk"]) + "\n", capture_output=True, text=True, encoding="utf-8", env=self.env(), cwd=self.tmp)
        out = [json.loads(x) for x in r.stdout.splitlines()]
        self.assertEqual(len(out), 8, r.stderr)
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(len(out[1]["result"]["tools"]), 15)
        self.assertIn("Lena Fuchs", out[2]["result"]["content"][0]["text"])
        self.assertIn("next", json.loads(out[3]["result"]["content"][0]["text"]))
        self.assertTrue(out[4]["result"]["isError"])
        self.assertEqual([x["error"]["code"] for x in out[5:]], [-32602, -32601, -32700])


class Kit(Case):
    def test_links_and_named_files_exist(self):
        import re
        docs = [*KIT.glob("*.md"), *(KIT / "docs").glob("*.md"), *(KIT / "knowledge").glob("*.md")]
        for d in docs:
            for link in re.findall(r"\]\(([^)#]+)\)", d.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((d.parent / link).exists(), (d.name, link))
        for s in (KIT / "skills").glob("*/SKILL.md"):
            text = s.read_text(encoding="utf-8")
            self.assertIn(f"name: {s.parent.name}\n", text)
            for f in re.findall(r"KIT/((?:docs|knowledge)/[\w.-]+?\.\w+)", text):
                self.assertTrue((KIT / f).exists(), (s.parent.name, f))

    def test_commands_named_in_the_skills_exist(self):
        import re
        from atlas.cli import build
        top = next(a for a in build()._actions if a.dest == "cmd").choices
        groups = {k: next((a.choices for a in v._actions if a.dest == "sub"), None) for k, v in top.items()}
        seen = 0
        for s in (KIT / "skills").glob("*/SKILL.md"):
            for span in re.findall(r"`([^`\n]+)`", s.read_text(encoding="utf-8")):
                w = span.split()
                if w[0] in groups and (len(w) > 1 or not groups[w[0]]):
                    seen += 1
                    p = top[w[0]]
                    if groups[w[0]]:
                        self.assertIn(w[1], groups[w[0]], (s.parent.name, span))
                        p = groups[w[0]][w[1]]
                    known = {o for a in p._actions for o in a.option_strings}
                    for flag in re.findall(r"--[a-z-]+", span):
                        self.assertIn(flag, known, (s.parent.name, span))
        self.assertGreater(seen, 40)
