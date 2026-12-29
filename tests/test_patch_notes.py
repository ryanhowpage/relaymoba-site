"""Run from the site root with python -B -m unittest discover -s tests."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import update_patch_notes as notes


class PatchNotesTest(unittest.TestCase):
    def test_title_fallback_in_daily_outputs(self):
        entries = [
            ("Voyagers: Coupler", ["The Tight Links talent raises that.", "Ferrite gains health."]),
            ("Items: Arc Driver", ["New passive, Capacitor Tap."]),
            ("Items: Spell Drain", ["Heals for one-third."]),
            ("New: Sharkbite", ["New Voyager: Sharkbite", "On foot he stacks marks."]),
            ("Systems: Bots", ["Bots move."]),
        ]
        with TemporaryDirectory() as root:
            source = Path(root, "data", "patch_notes.json")
            source.parent.mkdir()
            source.write_text(json.dumps({"entries": [
                {"date": "2026-12-28", "title": title, "notes": lines} for title, lines in entries
            ]}), encoding="utf8")
            names = (["Coupler", "Ferrite", "Sharkbite"], {}, ["Arc Driver"])
            with patch.object(notes, "ROOT", root), patch.object(notes, "load_names", return_value=names), \
                    patch.object(notes.sys, "argv", ["update_patch_notes.py", root]):
                notes.main()
            for suffix in ("days", "latest"):
                day, = json.loads(Path(root, f"patch-notes-{suffix}.json").read_text(encoding="utf8"))
                self.assertEqual(day["systems"], ["Bots move."])
                self.assertEqual([v["name"] for v in day["voyagers"]], ["Coupler", "Ferrite"])
                self.assertEqual([i["name"] for i in day["items"]], ["Arc Driver", "Spell Drain"])
                self.assertEqual(day["new"]["voyagers"][0]["notes"], entries[3][1])
