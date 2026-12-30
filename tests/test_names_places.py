from tests.base import Case
from atlas.names import match, soundex, split, variants
from atlas.places import region


class Names(Case):
    def test_soundex_as_the_national_archives_gives_it(self):
        for name, code in {"Washington": "W252", "Lee": "L000", "Ashcraft": "A261", "Tymczak": "T522", "Pfister": "P236", "Jackson": "J250"}.items():
            self.assertEqual(soundex(name), code, name)

    def test_spanish_names(self):
        self.assertEqual(split("Rosa Vidal Ferrer", "es")["surnames"], ["Vidal", "Ferrer"])
        self.assertEqual(split("Rosa María Vidal", "es")["surnames"], ["Vidal"])
        self.assertEqual(split("Juan de la Cruz", "es")["surnames"], ["de la Cruz"])

    def test_suffix_is_not_a_surname(self):
        self.assertEqual(split("John Kelly Jr.")["surnames"], ["Kelly"])
        self.assertEqual(split("Kelly, John")["given"], ["John"])

    def test_variants_carry_a_reason_and_do_not_repeat(self):
        v = variants("Hedwig Baumann", "", ["Tom Keane"])
        found = [x["search"] for x in v]
        self.assertEqual(len(found), len(set(map(str.lower, found))))
        self.assertTrue({"Hedwig Bauman", "Hedwig Keane", "Mrs. Tom Keane"} <= set(found))
        self.assertTrue(all(x["why"] for x in v))

    def test_match(self):
        self.assertGreaterEqual(match("Ada Brandt", "Ada Brant"), 0.6)
        self.assertGreaterEqual(match("William Kelly", "Bill Kelly"), 0.6)
        self.assertEqual(match("Ada Brandt", "Otto Brandt"), 0)
        self.assertEqual(match("Ada Brandt", "Ada Lorenz"), 0)


class Places(Case):
    def test_region(self):
        self.assertEqual(region("Dubuque, Iowa, USA"), "US-IA")
        self.assertEqual(region("Athens, Georgia, USA"), "US-GA")
        self.assertIsNone(region("Tbilisi, Georgia"))
