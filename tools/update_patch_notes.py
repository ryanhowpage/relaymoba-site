"""Refresh the site's patch notes from the game repo.

Writes two files, each a list of {date, title, notes} entries, newest first:
- patch-notes.json: LIVE notes, data/patch_notes.json on the game's main branch.
- patch-notes-dev.json: DEV notes, data/patch_notes_beta.json on the DEV branch
  (beta/nebula-touched). These are the same files the in-game Patch Notes screen
  reads, so the site always matches the game.

The pages group entries by date, so each day shows as one combined list.
Run hourly by .github/workflows/update-content.yml.
"""
import json
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/ryanhowpage/MOBA-prototype/"
SOURCES = [
    ("patch-notes.json", BASE + "main/data/patch_notes.json", "LIVE"),
    ("patch-notes-dev.json", BASE + "beta/nebula-touched/data/patch_notes_beta.json", "DEV"),
]
KEEP_DAYS = 60

failed = 0
for out, url, label in SOURCES:
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
    except Exception as exc:  # keep the old file if a branch or file is missing
        print("%s: could not read %s (%s); leaving %s as it is." % (label, url, exc, out))
        failed += 1
        continue
    entries = []
    days = []
    for e in data.get("entries", []):
        date = str(e.get("date", ""))
        if date not in days:
            if len(days) == KEEP_DAYS:
                break
            days.append(date)
        entries.append({"date": date, "title": str(e.get("title", "")), "notes": [str(n) for n in e.get("notes", [])]})
    if not entries:
        print("%s: no patch notes found; leaving %s as it is." % (label, out))
        failed += 1
        continue
    with open(out, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False)
    print("%s: wrote %d entries over %d days, newest: %s" % (label, len(entries), len(days), entries[0]["title"]))

if failed == len(SOURCES):
    sys.exit("No patch notes could be read.")
