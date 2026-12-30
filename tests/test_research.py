from tests.base import KIT, Case
from atlas import audit, connect, coverage, household, report, worklog
from atlas.model import KitError, init


class Connect(Case):
    def test_the_answer_already_on_file(self):
        hits = {h["record"]: h for h in connect.questions(self.marlow(), question="q1")[0]["hits"]}
        hilda = hits["hilda-marriage-1922"]
        self.assertEqual(hilda["would_name"], ["Otto Brandt", "Lena Fuchs"])
        self.assertEqual(len(hilda["facts"]), 3, "a witness must not be counted alone and again in a group")
        self.assertEqual(hits["census-1910-brant"]["route"], "may be the same person")
        self.assertIn("namesake", hits["census-1910-brandt-b"]["route"])
        self.assertEqual(hits["census-1910-brandt-b"]["facts"], [])

    def test_name_alone_is_not_evidence(self):
        ws = self.family({"x": {"name": "John Kelly", "born": "1890"}}, [
            {"id": "r1", "kind": "death", "date": "1950", "seen": "image", "people": [{"name": "John Kelly"}]}],
            [{"id": "q1", "person": "x", "kind": "parents", "text": "?"}])
        h = connect.questions(ws)[0]["hits"][0]
        self.assertEqual(h["verdict"], "name only: not evidence")

    def test_a_copy_is_not_a_second_witness(self):
        p = [{"name": "Ann Roe", "age": 20}, {"name": "Tom Roe", "age": 22}]
        a = {"id": "a", "kind": "marriage", "date": "1900-01-02", "seen": "image", "people": p}
        self.assertEqual(connect.pairs(self.family({}, [a, {**a, "id": "b", "copy_of": "a"}])), [])
        self.assertEqual(len(connect.pairs(self.family({}, [a, {**a, "id": "b"}]))), 1)

    def test_a_tree_is_only_a_pointer(self):
        p = [{"name": "Ann Roe", "age": 20}, {"name": "Tom Roe", "age": 22}]
        a = {"id": "a", "kind": "marriage", "date": "1900-01-02", "seen": "image", "people": p}
        self.assertIn("pointer only", connect.pairs(self.family({}, [a, {**a, "id": "b", "seen": "tree"}]))[0]["verdict"])

    def test_unknown_record(self):
        with self.assertRaises(KitError):
            connect.questions(self.marlow(), record="nope")


class Coverage(Case):
    def test_census_only_while_alive_and_in_the_right_place(self):
        ws = self.family({"x": {"name": "X Y", "born": "1903", "died": "1935", "birthplace": "Dubuque, Iowa, USA"}})
        years = {c["year"] for c in coverage.expected(ws, "x") if c["rule"] == "us-census"}
        self.assertEqual(years, {1910, 1920, 1930})
        self.assertFalse([c for c in coverage.expected(ws, "x") if c["rule"].startswith(("gb-", "us-ny"))])

    def test_search_state(self):
        ws = self.family({"x": {"name": "X Y", "born": "1903", "died": "1935", "birthplace": "Dubuque, Iowa, USA"}})
        worklog.log_search(ws, person="x", rule="us-census", collection="1910 census", years=[1910, 1910], outcome="absent")
        states = {c["year"]: c["state"] for c in coverage.expected(ws, "x") if c["rule"] == "us-census"}
        self.assertEqual(states[1910], "partly searched")
        self.assertEqual(states[1920], "open")

    def test_next_leaves_living_people_alone(self):
        self.assertNotIn("ellen", {c["person"] for c in coverage.next_cells(self.marlow(), limit=99)})

    def test_a_tree_without_dates_says_so(self):
        self.assertIn("no birth year", coverage.limits(self.family({"a": {"name": "A B"}, "b": {"name": "B C"}})))
        self.assertIsNone(coverage.limits(self.marlow()))

    def test_living_flag_does_not_hide_from_the_death_sweep(self):
        ws = self.family({"x": {"name": "X Y", "born": "1890", "living": True}})
        self.assertEqual(coverage.death_sweep(ws)[0]["age_now"], 136)

    def test_every_rule_is_well_formed(self):
        for r in coverage.rules():
            self.assertTrue(r["id"] and r["name"] and r["kind"] and r["where"], r)
            self.assertIn("checked", r)
            if r["checked"]:
                self.assertTrue(r.get("source", "").startswith("https://"), r["id"])

    def test_household(self):
        t = household.age_table(self.marlow(), "ada")
        self.assertIn(1910, {r["year"] for r in t["rows"]})
        self.assertIn("(leave blank)", t["rows"][0]["fields"]["surname"])


class Audit(Case):
    def problems(self, people):
        return " | ".join(f"{x['level']}: {x['problem']}" for x in audit.audit(self.family(people)))

    def test_impossible_things(self):
        s = self.problems({"m": {"name": "M A", "sex": "F", "born": "1900", "died": "1910"}, "c": {"name": "C A", "born": "1911", "parents": ["m"]}})
        self.assertIn("M A was 11 at this birth", s)
        self.assertIn("after M A died", s)
        self.assertIn("error: died 1880, before the birth", self.problems({"x": {"name": "X Y", "born": "1890", "died": "1880"}}))
        self.assertIn("own ancestor", self.problems({"a": {"name": "A A", "parents": ["b"]}, "b": {"name": "B B", "parents": ["a"]}}))

    def test_claims_without_support(self):
        s = self.problems({"a": {"name": "A A", "tier": "Record"}, "b": {"name": "B B", "tier": "Probable"}})
        self.assertIn("no record on file was read as an image", s)
        self.assertIn("without the reasoning", s)

    def test_the_example_is_sound(self):
        self.assertFalse([x for x in audit.audit(self.marlow()) if x["level"] == "error"])


class Work(Case):
    def test_absent_needs_its_scope(self):
        ws = self.marlow()
        s = worklog.log_search(ws, collection="Deaths", outcome="absent")
        self.assertEqual((s["outcome"], s["claimed"], len(s["missing"])), ("partial", "absent", 5))
        s = worklog.log_search(ws, collection="Deaths", outcome="absent", years=[1900, 1910], where="Dubuque", names=["Brandt", "Brant"], relatives=["Otto"], control="Marlow")
        self.assertEqual(s["outcome"], "absent")

    def flat(self, ws, method):
        p = worklog.start_pass(ws, "Brandt", "q", "d", "h", method)
        worklog.end_pass(ws, p["id"], next_step="other")

    def test_two_flat_passes_force_a_new_method(self):
        ws = self.marlow()
        self.flat(ws, "census index")
        self.flat(ws, "census index 2")
        with self.assertRaisesRegex(KitError, "already used"):
            worklog.start_pass(ws, "Brandt", "q", "d", "h", "census index", ["a", "b", "c"])
        with self.assertRaisesRegex(KitError, "three methods"):
            worklog.start_pass(ws, "Brandt", "q", "d", "h", "witnesses")
        self.assertTrue(worklog.start_pass(ws, "Brandt", "q", "d", "h", "witnesses", ["a", "b", "c"]))

    def test_a_find_must_meet_the_open_questions(self):
        ws = self.marlow()
        p = worklog.start_pass(ws, "Brandt", "q", "d", "h", "m")
        with self.assertRaisesRegex(KitError, "open questions"):
            worklog.end_pass(ws, p["id"], moved="found it")

    def test_free_before_paid(self):
        with self.assertRaises(KitError):
            worklog.add_request(self.marlow(), "certificate", "county", "q1", "yes")

    def test_register_finds_the_run(self):
        ws = self.marlow()
        names = [f"{a}{b}" for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" for b in "aehilnoruy"] * 1
        frames = {i + 1: names[i // 4] for i in range(len(names) * 4)}
        target, looks = "Mo", 0
        s = worklog.Register(ws, "roll").start(target, 1, len(frames))
        while s["state"] == "searching":
            f, looks = s["next_frame"], looks + 1
            s = worklog.Register(ws, "roll").look(f, frames[f], frames[f])
            self.assertLess(looks, 20)
        self.assertEqual(s["state"], "read the run")
        self.assertTrue({f for f, n in frames.items() if n == target} <= set(s["unread"]))
        s = worklog.Register(ws, "roll").mark_read(s["range"][0], s["range"][1])
        self.assertEqual(s["state"], "absent from the ordered run")

    def test_register_out_of_order(self):
        r = worklog.Register(self.marlow(), "roll")
        r.start("M", 1, 100)
        r.look(50, "Z", "Z")
        self.assertEqual(r.look(60, "A", "B")["state"], "order broken")

    def test_the_kit_never_holds_a_family(self):
        with self.assertRaises(KitError):
            init(KIT / "my-family")
        self.assertFalse((KIT / "my-family").exists())


class Report(Case):
    def test_the_blank_form_is_not_ready(self):
        self.assertFalse(report.check(report.TEMPLATE.format(title="x"))["ready"])

    def test_certainty_needs_an_original(self):
        r = report.check("## Question\n\nThis proves that Otto was the father. Tier: Lead")
        self.assertFalse(r["ready"])
        self.assertIn("proves", str(r))
