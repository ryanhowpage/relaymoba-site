"""Rebuild voyagers.json and Voyager art from a checkout of the game's main branch.

Usage: python tools/build_voyagers.py <game checkout> <kits.json>
kits.json comes from tools/godot/dump.gd run in that checkout (in-game tooltip
text, so the numbers always match the game). Portraits are copied from the
game's art/portraits folder.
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


def save_png(src, dst, size):
    if not os.path.exists(src):
        return False
    img = Image.open(src).convert("RGBA")
    if img.size != (size, size):
        img = img.resize((size, size), Image.LANCZOS)
    img.save(dst, optimize=True)
    return True


kits = json.load(open(KITS, encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
roster = []
for c in sorted(kits, key=lambda c: s(c.get("name")).lower()):
    vid = s(c["key"])
    kit = []
    p = c.get("passive") or {}
    if p:
        kit.append({"k": "P", "n": s(p.get("name"))})
    order = {"Q": 0, "W": 1, "E": 2, "R": 3}
    for a in sorted(c.get("abilities", []), key=lambda a: order.get(s(a.get("key")).upper(), 9)):
        kit.append({"k": s(a.get("key")).upper(), "n": s(a.get("name"))})
    roster.append({"id": vid, "name": s(c.get("name")), "cls": cls_name(c.get("class")), "title": s(c.get("title")),
                   "faction": s(c.get("faction")), "desc": s(c.get("description")), "lore": s(c.get("lore")), "kit": kit})
    save_png(os.path.join(GAME, "art/portraits", vid + ".png"), os.path.join(OUT, vid + "-portrait.png"), 128)

# Site-side fixes for art that is out of date in the game repo: any file in
# tools/overrides/ (named like assets/v/, e.g. astronaut-portrait.png) wins.
# Delete an override once the game's own art is updated.
ov = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overrides")
if os.path.isdir(ov):
    for f in sorted(os.listdir(ov)):
        if f.endswith(".png") or f.endswith(".webp"):
            Image.open(os.path.join(ov, f)).save(os.path.join(OUT, f), optimize=True)
            print("override:", f)

if not roster:
    sys.exit("No Voyagers found; leaving the site as it is.")
with open("voyagers.json", "w", encoding="utf-8") as f:
    json.dump(roster, f, ensure_ascii=False)
print("Wrote %d Voyagers" % len(roster))
