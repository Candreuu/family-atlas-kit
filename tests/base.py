import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
os.environ["ATLAS_TODAY"] = "2026-12-29"

from atlas.model import Workspace, init  # noqa: E402


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def marlow(self):
        shutil.copytree(KIT / "examples" / "marlow", self.tmp / "marlow")
        return Workspace(self.tmp / "marlow")

    def family(self, people=None, records=(), questions=()):
        root = init(self.tmp / f"f{len(list(self.tmp.iterdir()))}")
        (root / "family.json").write_text(json.dumps({"version": 1, "title": "T", "root": None, "people": {
            k: {"id": k, "name": k, **v} for k, v in (people or {}).items()}}), encoding="utf-8")
        for r in records:
            (root / "records" / f"{r['id']}.json").write_text(json.dumps(r), encoding="utf-8")
        (root / "questions.json").write_text(json.dumps(list(questions)), encoding="utf-8")
        return Workspace(root)
