"""Refresh patch-notes.json from the game's main branch.

Reads data/patch_notes.json from ryanhowpage/MOBA-prototype (main = LIVE only)
and keeps the newest entries. Run by .github/workflows/update-content.yml.
"""
import json
import sys
import urllib.request

SOURCE = "https://raw.githubusercontent.com/ryanhowpage/MOBA-prototype/main/data/patch_notes.json"
KEEP = 8

with urllib.request.urlopen(SOURCE, timeout=30) as r:
    data = json.load(r)
entries = [
    {"date": str(e.get("date", "")), "title": str(e.get("title", "")), "notes": [str(n) for n in e.get("notes", [])]}
    for e in data.get("entries", [])[:KEEP]
]
if not entries:
    sys.exit("No patch notes found; leaving the site as it is.")
with open("patch-notes.json", "w", encoding="utf-8") as f:
    json.dump(entries, f, ensure_ascii=False)
print("Wrote %d entries, newest: %s" % (len(entries), entries[0]["title"]))
