"""Rebuild voyagers.json and Voyager art from a checkout of the game's main branch.

Usage: python tools/build_voyagers.py <game checkout> <kits.json>
kits.json comes from tools/godot/dump.gd run in that checkout. voyagers.json has
only what the pages list (id, name, class); the kits are in the Voyager Codex.
Portraits are copied from the game's art/portraits folder, and the home page's
picture tiles are small copies of art/splash.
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


def save_tile(src, name):
    if not os.path.exists(src):
        return
    img = Image.open(src).convert("RGB")
    img.thumbnail((400, 225), Image.LANCZOS)
    img.save(os.path.join(OUT, name + ".webp"), "WEBP", quality=80)


kits = json.load(open(KITS, encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
roster = []
for c in sorted(kits, key=lambda c: s(c.get("name")).lower()):
    vid = s(c["key"])
    roster.append({"id": vid, "name": s(c.get("name")), "cls": cls_name(c.get("class"))})
    save_portrait(os.path.join(GAME, "art/portraits", vid + ".png"), vid + "-portrait")
    save_tile(os.path.join(GAME, "art/splash", vid + ".jpg"), vid + "-tile")

if not roster:
    sys.exit("No Voyagers found; leaving the site as it is.")
with open("voyagers.json", "w", encoding="utf-8") as f:
    json.dump(roster, f, ensure_ascii=False)
print("Wrote %d Voyagers" % len(roster))
