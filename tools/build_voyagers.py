"""Rebuild voyagers.json and Voyager art from a checkout of the game's main branch.

Usage: python tools/build_voyagers.py <game checkout> <kits.json>
kits.json comes from tools/godot/dump.gd run in that checkout. voyagers.json has
only what the pages list (id, name, class); the kits are in the Voyager Codex.
Portraits are copied from the game's art/portraits folder.
"""
import json
import os
import sys

from PIL import Image

GAME, KITS = sys.argv[1], sys.argv[2]
OUT = "assets/v"
CLASS = {"warden": "Warden", "tank": "Tank", "fighter": "Fighter", "engage": "Engage", "assassin": "Assassin",
         "mage": "Mage", "marksman": "Marksman", "enchanter": "Enchanter"}


def s(x):
    return "" if x is None else str(x)


def cls_name(v):
    t = s(v)
    return CLASS.get(t.lower(), t[:1].upper() + t[1:])


def save_portrait(src, name):
    if not os.path.exists(src):
        return
    img = Image.open(src).convert("RGBA")
    if img.size != (128, 128):
        img = img.resize((128, 128), Image.LANCZOS)
    img.save(os.path.join(OUT, name + ".webp"), "WEBP", quality=82)


kits = json.load(open(KITS, encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
roster = []
for c in sorted(kits, key=lambda c: s(c.get("name")).lower()):
    vid = s(c["key"])
    roster.append({"id": vid, "name": s(c.get("name")), "cls": cls_name(c.get("class"))})
    save_portrait(os.path.join(GAME, "art/portraits", vid + ".png"), vid + "-portrait")

# Site-side fixes for art that is out of date in the game repo: any file in
# tools/overrides/ (<id>-portrait.png) wins.
# Delete an override once the game's own art is updated.
ov = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overrides")
if os.path.isdir(ov):
    for f in sorted(os.listdir(ov)):
        if f.endswith(".png"):
            save_portrait(os.path.join(ov, f), f[:-4])
            print("override:", f)

if not roster:
    sys.exit("No Voyagers found; leaving the site as it is.")
with open("voyagers.json", "w", encoding="utf-8") as f:
    json.dump(roster, f, ensure_ascii=False)
print("Wrote %d Voyagers" % len(roster))
