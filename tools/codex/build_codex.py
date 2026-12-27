"""Build the Item Codex, Voyager Codex and Build Creator pages from the game's main branch.

Usage: python tools/codex/build_codex.py <game checkout> <codex_kits.json> [<previous game checkout>]

codex_kits.json comes from tools/codex/codex_dump.gd run in the game checkout
(the game's own tooltip text, so numbers match what players see). With a
previous checkout, items and Voyagers that are new or changed since then get
marked; without one, no marks are shown. Writes codex/items.html,
codex/voyagers.html and codex/builds.html, and their pictures under assets/items
and assets/v. Only main (LIVE) content goes here.
"""
import json
import os
import re
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tres import parse_tres  # noqa: E402

GAME, KITS = sys.argv[1], sys.argv[2]
PREV = sys.argv[3] if len(sys.argv) > 3 else None
OUT = "codex"

FIELDS = ["attack_damage", "attack_speed_pct", "armor_pen", "flat_armor_pen", "lifesteal", "ability_power", "energy_pen",
          "flat_energy_pen", "ability_haste", "max_hp", "armor", "energy_resist", "max_mana", "hp_regen", "mana_regen",
          "move_speed", "heal_shield_power", "crit_chance", "crit_damage", "spell_crit_chance", "spell_crit_damage",
          "tenacity", "spell_drain", "max_hp_pct"]


def pct(v):
    return f"{round(v * 100)}%"


LBL = {"attack_damage": lambda v: (f"+{int(v)}", "KIN"), "attack_speed_pct": lambda v: ("+" + pct(v), "attack speed"),
       "armor_pen": lambda v: (pct(v), "kinetic pen"), "flat_armor_pen": lambda v: (f"+{int(v)}", "kinetic pen"),
       "lifesteal": lambda v: ("+" + pct(v), "lifesteal"), "ability_power": lambda v: (f"+{int(v)}", "NRG"),
       "energy_pen": lambda v: (pct(v), "energy pen"), "flat_energy_pen": lambda v: (f"+{int(v)}", "energy pen"),
       "ability_haste": lambda v: (f"+{int(v)}", "ability haste"), "max_hp": lambda v: (f"+{int(v)}", "health"),
       "armor": lambda v: (f"+{int(v)}", "Kinetic Resist"), "energy_resist": lambda v: (f"+{int(v)}", "Energy Resist"),
       "max_mana": lambda v: (f"+{int(v)}", "mana"), "hp_regen": lambda v: (f"+{v:.1f}", "health/s"),
       "mana_regen": lambda v: (f"+{v:.1f}", "mana/s"), "move_speed": lambda v: (f"+{v:.2f}", "move speed"),
       "heal_shield_power": lambda v: ("+" + pct(v), "heal & shield power"),
       "crit_chance": lambda v: ("+" + pct(v), "crit chance"), "crit_damage": lambda v: ("+" + pct(v), "crit damage"),
       "spell_crit_chance": lambda v: ("+" + pct(v), "spell crit chance"),
       "spell_crit_damage": lambda v: ("+" + pct(v), "spell crit damage"),
       "tenacity": lambda v: ("+" + pct(v), "tenacity"), "spell_drain": lambda v: ("+" + pct(v), "spell drain"),
       "max_hp_pct": lambda v: ("+" + pct(v), "max health")}
KINDS = {"attack_damage": "k", "attack_speed_pct": "k", "armor_pen": "k", "flat_armor_pen": "k", "lifesteal": "k",
         "crit_chance": "k", "crit_damage": "k", "ability_power": "e", "energy_pen": "e", "flat_energy_pen": "e",
         "spell_crit_chance": "e", "spell_crit_damage": "e", "spell_drain": "e", "max_hp": "d", "armor": "d",
         "energy_resist": "d", "tenacity": "d", "max_hp_pct": "d", "hp_regen": "d", "heal_shield_power": "s",
         "mana_regen": "s", "max_mana": "u", "ability_haste": "u", "move_speed": "u"}
SUPPORT = {"aura", "support_haste", "low_hp_power", "conduit", "overflow", "bond", "chime", "censer"}
ORDER = ["Tank", "Engage", "Warden", "Fighter", "Assassin", "Marksman", "Mage", "Enchanter"]
DEF = {"max_hp": 600, "hp_per_level": 95, "hp_regen": 1.5, "max_mana": 300, "mana_per_level": 20, "mana_regen": 3,
       "mana_regen_per_level": 0, "attack_damage": 58, "ad_per_level": 3, "attack_speed": 0.68, "attack_range": 5.5,
       "armor": 25, "armor_per_level": 4, "energy_resist": 30, "energy_resist_per_level": 1.25, "move_speed": 3.4,
       "move_speed_per_level": 0, "sight_radius": 10}
STATKEYS = list(DEF)


def resource(text):
    secs = parse_tres(text)
    res = [s for s in secs if s["_kind"] == "resource"]
    if not res:
        return None, {}
    subs = {s.get("_id"): s for s in secs if s["_kind"] == "sub_resource"}
    return dict(res[0]), subs


def deref(v, subs):
    if isinstance(v, str) and v.startswith("@") and v[1:] in subs:
        return {k: deref(x, subs) for k, x in subs[v[1:]].items() if not k.startswith("_") and k != "script"}
    if isinstance(v, list):
        return [deref(x, subs) for x in v]
    return v


def load_game(root):
    items, champs = {}, {}
    d = os.path.join(root, "data", "items")
    for f in sorted(os.listdir(d)):
        if f.endswith(".tres"):
            r, subs = resource(open(os.path.join(d, f), encoding="utf-8").read())
            if r and "id" in r and "tier" in r:
                if isinstance(r.get("active"), str):
                    r["active"] = deref(r["active"], subs)
                r.pop("script", None)
                r.pop("icon", None)
                items[r["id"]] = r
    d = os.path.join(root, "data")
    for f in sorted(os.listdir(d)):
        if f.endswith(".tres"):
            r, subs = resource(open(os.path.join(d, f), encoding="utf-8", errors="replace").read())
            if r and "champion_class" in r:
                for k in ("abilities", "passive", "talents", "pet"):
                    if k in r:
                        r[k] = deref(r[k], subs)
                r.pop("script", None)
                champs[f[:-5]] = r
    return items, champs


def icon(path, size, name):
    """Saves a small WebP copy as assets/<name>.webp and returns its address as seen from the codex pages."""
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGBA")
    im.thumbnail((size, size), Image.LANCZOS)
    im.save(f"assets/{name}.webp", "WEBP", quality=82)
    return f"../assets/{name}.webp"


def g(it, f):
    return float(it.get(f, 0) or 0)


def n(v):
    v = float(v or 0)
    return str(int(v)) if v == int(v) else f"{v:.2f}".rstrip("0").rstrip(".")


dev, champs = load_game(GAME)
main, mchamps = load_game(PREV) if PREV else ({}, {})
CMP = bool(PREV)
kits = json.load(open(KITS, encoding="utf-8"))
sha = subprocess.run(["git", "-C", GAME, "log", "-1", "--format=%h"], capture_output=True, text=True).stdout.strip() or "main"
psha = subprocess.run(["git", "-C", PREV, "log", "-1", "--format=%h"], capture_output=True, text=True).stdout.strip() if PREV else ""
ART = os.path.join(GAME, "art")
os.makedirs("assets/items", exist_ok=True)
os.makedirs("assets/v", exist_ok=True)
icons = {i: icon(os.path.join(ART, "items", i + ".png"), 80, f"items/{i}") for i in dev}
icons = {k: v for k, v in icons.items() if v}


def cat(it):
    t = it["tier"]
    if t != "completed":
        return t
    if it.get("unique_group") == "boots":
        return "boots"
    if it.get("effect") == "starless":
        return "nebula"
    if g(it, "heal_shield_power") > 0 or it.get("effect") in SUPPORT:
        return "support"
    k = g(it, "attack_damage") / 35 + g(it, "attack_speed_pct") / .25 + g(it, "crit_chance") / .2 + g(it, "armor_pen") / .2 + g(it, "flat_armor_pen") / 10 + g(it, "lifesteal") / .1 + g(it, "crit_damage") / .3
    e = g(it, "ability_power") / 50 + g(it, "energy_pen") / .2 + g(it, "flat_energy_pen") / 10 + g(it, "spell_crit_chance") / .2 + g(it, "spell_drain") / .1 + g(it, "spell_crit_damage") / .3
    d = g(it, "max_hp") / 300 + g(it, "armor") / 40 + g(it, "energy_resist") / 40 + g(it, "tenacity") / .2 + g(it, "max_hp_pct") / .06
    if k >= e and k >= d:
        return "fighter" if d >= 0.5 * k else "kinetic"
    if e >= d:
        return "energy"
    return "fighter" if k >= 0.5 * d else "defense"


into = {}
for i, it in dev.items():
    for c in set(it.get("recipe") or []):
        into.setdefault(c, []).append(i)


def first_res(path):
    r, _ = resource(open(path, encoding="utf-8").read())
    return r or {}


builds = first_res(os.path.join(GAME, "data", "items", "champion_builds.tres")).get("builds", {})
recs = first_res(os.path.join(GAME, "data", "items", "shop_rules.tres")).get("recommended_builds", {})
cls_of, voy_of = {}, {}
for cid, paths in builds.items():
    c = champs.get(cid)
    if not c:
        continue
    for p in paths:
        ids = [p[k][0] for k in ("start", "boots") if k in p] + [x[0] for k in ("core", "flex") for x in p.get(k, [])]
        for iid in ids:
            cls_of.setdefault(iid, set()).add(c["champion_class"])
            voy_of.setdefault(iid, set()).add(c["display_name"])
for k, ids in recs.items():
    if k != "default":
        for iid in ids:
            cls_of.setdefault(iid, set()).add(k)
derived, changed = {}, True
while changed:
    changed = False
    for iid in dev:
        if iid in cls_of:
            continue
        acc = set()
        for p in into.get(iid, []):
            acc |= cls_of.get(p, set()) | derived.get(p, set())
        if acc and derived.get(iid) != acc:
            derived[iid] = acc
            changed = True
FALL = {"kinetic": ["Marksman", "Fighter", "Assassin"], "fighter": ["Fighter", "Assassin"], "energy": ["Mage"],
        "defense": ["Tank", "Engage", "Warden"], "support": ["Enchanter", "Warden"], "nebula": ["Assassin", "Marksman", "Mage"]}


def suited(iid, it):
    if it["tier"] == "consumable" or it.get("ward_slot"):
        return ORDER, "any"
    if iid in cls_of:
        return [c for c in ORDER if c in cls_of[iid]], "builds"
    if iid in derived:
        return [c for c in ORDER if c in derived[iid]], "parts"
    return FALL.get(cat(it), []), "stats"


def item_changes(m, it):
    parts = []
    if m.get("cost") != it.get("cost"):
        parts.append(f"cost {m.get('cost')}g → {it.get('cost')}g")
    if m.get("recipe") != it.get("recipe"):
        parts.append("new recipe")
    for f in FIELDS:
        if g(m, f) != g(it, f):
            parts.append(f"{LBL[f](g(it, f) or g(m, f))[1]} {LBL[f](g(m, f))[0] if g(m, f) else '0'} → {LBL[f](g(it, f))[0] if g(it, f) else '0'}")
    if m.get("active") != it.get("active"):
        parts.append("active reworked" if m.get("active") else "active added")
    mp, ip = m.get("effect_params") or {}, it.get("effect_params") or {}
    for k in sorted(set(mp) | set(ip)):
        if mp.get(k) != ip.get(k):
            parts.append(f"{k.replace('_', ' ')} {mp.get(k, 'none')} → {ip.get(k, 'removed')}")
    if not parts and m != it:
        parts.append("description reworded")
    return parts or None


items = []
for i, it in dev.items():
    stats = []
    for f in FIELDS:
        v = g(it, f)
        if v:
            a, b = LBL[f](v)
            stats.append([a, b, KINDS[f]])
    paras = [p.strip() for p in (it.get("description") or "").split("\n\n") if p.strip()]
    act = it.get("active") if isinstance(it.get("active"), dict) else None
    cl, src = suited(i, it)
    items.append(dict(id=i, n=it.get("display_name", i), t=it["tier"], c=cat(it), cost=it.get("cost", 0), r=it.get("recipe") or [],
                      into=sorted(into.get(i, []), key=lambda x: (dev[x].get("cost", 0), x)), idn=it.get("identity", ""),
                      fl=paras[0] if len(paras) > 1 else "", body=paras[1:] if len(paras) > 1 else paras, st=stats,
                      s={f: it[f] for f in FIELDS if it.get(f)}, u=bool(it.get("unique")), ug=it.get("unique_group", ""),
                      ward=bool(it.get("ward_slot")), buy=it.get("purchasable", True), stack=it.get("max_stack", 1),
                      eff=it.get("effect", "none"), act={"cd": act.get("cooldown"), "kind": act.get("kind")} if act else None,
                      new=CMP and i not in main, chg=item_changes(main[i], it) if CMP and i in main else None,
                      up=it.get("upgrades_to", ""), cls=cl, clsrc=src, voy=sorted(voy_of.get(i, []))))

FR = [os.path.join(GAME, "data", "forge_rules.tres"), os.path.join(GAME, "data", "items", "forge_rules.tres")]
fr = open(next(f for f in FR if os.path.exists(f)), encoding="utf-8").read()
opts = []
for m in re.finditer(r'display_name = "([^"]+)"\nstats = (\{[^}]*\})', fr):
    st = json.loads(m.group(2))
    opts.append([m.group(1), ", ".join(" ".join(LBL[k](v)) for k, v in st.items())])
forge = dict(opts=opts, **{k: float(re.search(k + r" = ([\d.]+)", fr).group(1)) for k in
                           ["base_price", "price_step", "max_per_stat", "completed_needed", "overcharge_chance", "overcharge_mult"]})

# Voyagers
relics = {}
rd = os.path.join(GAME, "data", "relics")
for f in os.listdir(rd) if os.path.isdir(rd) else []:
    if f.endswith(".tres"):
        r = first_res(os.path.join(rd, f))
        if "id" in r:
            relics[r["id"]] = r.get("display_name", r["id"])


def color(s):
    m = re.findall(r"[\d.]+", str(s))
    return "#%02x%02x%02x" % tuple(int(float(x) * 255) for x in m[:3]) if len(m) >= 3 else "#888888"


voy, used = [], set()
for cid, c in champs.items():
    def gv(k):
        return float(c.get(k, DEF[k]))

    def pl(b, p):
        return f"{n(gv(b))}" + (f" (+{n(gv(p))}/lvl)" if gv(p) else "")
    stats = [["Health", pl("max_hp", "hp_per_level")], ["Health regen", n(gv("hp_regen")) + "/s"],
             ["Mana", pl("max_mana", "mana_per_level") if gv("max_mana") else "None"],
             ["Mana regen", n(gv("mana_regen")) + "/s" + (f" (+{n(gv('mana_regen_per_level'))}/lvl)" if gv("mana_regen_per_level") else "")],
             ["Kinetic (KIN)", pl("attack_damage", "ad_per_level")], ["Attack speed", n(gv("attack_speed"))],
             ["Attack range", "Melee (" + n(gv("attack_range")) + " m)" if gv("attack_range") < 3 else n(gv("attack_range")) + " m"],
             ["Kinetic Resist", pl("armor", "armor_per_level")], ["Energy Resist", pl("energy_resist", "energy_resist_per_level")],
             ["Move speed", pl("move_speed", "move_speed_per_level")], ["Sight", n(gv("sight_radius")) + " m"]]
    kit = kits.get(cid, {"abilities": [], "passive": {}})
    dmg = [a for a in kit["abilities"] if a.get("dtype")]
    share = sum(1 for a in dmg if a["dtype"] == "energy") / (1 + len(dmg))
    prof = "Energy" if share >= .55 else "Kinetic" if share <= .3 else "Mixed"
    ab = []
    for a in kit["abilities"]:
        k, name = a["key"].lower(), f"v/{cid}-{a['key']}"
        ab.append(dict(a, icon=icon(f"{ART}/abilities/{cid}_c{k}.png", 64, name) or icon(f"{ART}/abilities/{cid}_{k}.png", 64, name)
                          or icon(f"{ART}/abilities/{cid}_{k}1.png", 64, name)))
    pas = dict(kit["passive"], icon=icon(f"{ART}/abilities/{cid}_passive.png", 64, f"v/{cid}-P")) if kit["passive"] else None
    tal = [{"lvl": t.get("level"), "opts": [[o.get("display_name", ""), o.get("description", "")] for o in t.get("options", [])]}
           for t in c.get("talents", []) if isinstance(t, dict)]
    bl = []
    for p in builds.get(cid, []):
        ids = ([("Start", p["start"])] if "start" in p else []) + ([("Boots", p["boots"])] if "boots" in p else [])
        ids += [("Core", x) for x in p.get("core", [])] + [("Flex", x) for x in p.get("flex", [])]
        used.update(x[0] for _, x in ids)
        rel = p.get("relic")
        bl.append({"name": p.get("name", ""), "tag": p.get("tag", ""),
                   "items": [[role, x[0], dev.get(x[0], {}).get("display_name", x[0]), x[1] if len(x) > 1 else ""] for role, x in ids],
                   "relic": [relics.get(rel[0], rel[0]), rel[1] if len(rel) > 1 else ""] if rel else None})
    chg = None
    if CMP and cid in mchamps:
        m, parts = mchamps[cid], []
        sd = [k for k in STATKEYS if float(m.get(k, DEF[k])) != gv(k)]
        if sd:
            parts.append("base stats (" + ", ".join(f"{k.replace('_', ' ')} {n(m.get(k, DEF[k]))} → {n(gv(k))}" for k in sd) + ")")
        ma = {a.get("key"): a for a in m.get("abilities", []) if isinstance(a, dict)}
        for a in c.get("abilities", []):
            if isinstance(a, dict) and ma.get(a.get("key")) != a:
                same = a.get("key") in ma and ma[a.get("key")].get("display_name") == a.get("display_name")
                parts.append(f"{a.get('key')} {a.get('display_name')}" + (" retuned" if same else " (new ability)"))
        for k in ("passive", "talents", "description", "lore", "backstory", "title"):
            if m.get(k) != c.get(k):
                parts.append(k)
        chg = parts or None
    pet = c.get("pet")
    voy.append(dict(id=cid, n=c.get("display_name", cid), cls=c.get("champion_class", ""), title=c.get("title", ""),
                    fac=c.get("faction", ""), role=c.get("story_role", ""), desc=c.get("description", ""), lore=c.get("lore", ""),
                    back=c.get("backstory", ""), col=color(c.get("color_tint")), st=stats, prof=prof, pas=pas, ab=ab, tal=tal, bl=bl,
                    pet=pet.get("display_name") if isinstance(pet, dict) else None, new=CMP and cid not in mchamps, chg=chg,
                    por=icon(f"{ART}/portraits/{cid}.png", 176, f"v/{cid}-large"),
                    b={k: gv(k) for k in DEF}))
voy.sort(key=lambda x: (ORDER.index(x["cls"]) if x["cls"] in ORDER else 99, x["n"]))

BASE = open(os.path.join(HERE, "base.css"), encoding="utf-8").read()
SRC = f"Read from the game's main branch (LIVE, commit {sha})" + (f" and compared with commit {psha}" if CMP else "")


def page(tpl, data, name):
    html = open(os.path.join(HERE, tpl), encoding="utf-8").read().replace("/*BASECSS*/", BASE)
    html = html.replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(html)
    print(name, len(html))


common = dict(cmp=CMP, src=SRC, order=ORDER, main_count=len(main) if CMP else 0)
page("items.html", dict(items=items, icons=icons, forge=forge, **common), "items.html")
vc = dict(common, main_count=len(mchamps) if CMP else 0)
page("voyagers.html", dict(v=[{k: x for k, x in v.items() if k != "b"} for v in voy], ii={k: icons[k] for k in sorted(used) if k in icons}, **vc), "voyagers.html")
bitems = [dict(id=x["id"], n=x["n"], t=x["t"], c=x["c"], cost=x["cost"], st=x["st"], s=x["s"], cls=x["cls"],
               act=x["act"]["cd"] if x["act"] else None, u=x["u"], ug=x["ug"], ward=x["ward"], idn=x["idn"], new=x["new"],
               buy=x["buy"], stack=x["stack"], noslot=x["ward"] or x["id"] == "forge_core",
               body=[p for p in x["body"] if not p.startswith("Advanced item")], fl=x["fl"], r=x["r"], into=x["into"],
               chg=x["chg"], voy=x["voy"]) for x in items]
bvoy = [dict(pas=v["pas"], ab=v["ab"], id=v["id"], n=v["n"], cls=v["cls"], title=v["title"], prof=v["prof"], por=v["por"], b=v["b"],
             bl=[{"name": b["name"], "tag": b["tag"], "items": [[i[0], i[1]] for i in b["items"]]} for b in v["bl"]]) for v in voy]
page("builds.html", dict(items=bitems, voy=bvoy, icons=icons, **common), "builds.html")
