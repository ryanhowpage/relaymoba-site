"""Refresh the site's patch notes from the game's main branch (LIVE only).

Usage: python tools/update_patch_notes.py <game checkout>
Reads data/patch_notes.json, the same file the in-game Patch Notes screen reads,
and writes patch-notes-days.json: one combined list per day, newest first,
sorted the way Ryan asked (12/8):
    New      new Voyagers, items and mechanics, in their final form only; other
             notes that day about a new Voyager or item are left out (the
             release supersedes them)
    Voyagers one bold header per Voyager, A-Z
    Items    one bold header per item, A-Z
    Systems  everything else

Also writes patch-notes-latest.json: the newest 3 of those days, for the home page.

Voyager names (and their ability names) come from codex/voyagers.html; item names
come from codex/items.html. Both are rebuilt from main by the same workflow.
Run hourly by .github/workflows/update-content.yml.
"""
import json
import os
import re
import sys

KEEP_DAYS = 60
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A note that announces a release starts with one of these.
NEW_RE = re.compile(r"^New (?:[a-z]+ )?(Voyagers?|items?|objectives?|modes?|mechanics?|maps?|relics?|camps?|systems?|features?)\b(?: on (?:DEV|the DEV BUILD))?\s*[:(]?", re.I)
# "The Drone Druid, Keeper of the Swarm, joins the Drifters as ..." also announces a Voyager.
JOIN_RE = re.compile(r"^(.+?), [^,]+, joins the ")
# Words that are also single-word ability names but too common to trust.
COMMON = {"Passive", "Roll", "Dash", "Slam", "Spin", "Shield", "Blink", "Strike", "Charge", "Leap", "Pull", "Push", "Mark",
          "Gather", "Dense", "Focus", "Rally", "Guard", "Surge", "Pulse", "Burst", "Drain", "Taunt", "Hook", "Grab", "Bash",
          "Fence", "Drop", "Paint", "Belt", "Align", "Attract", "Double", "Fortify", "Barrier", "Recall", "Overload", "Scatter"}


def load_names():
    html = open(os.path.join(ROOT, "codex", "voyagers.html"), encoding="utf-8").read()
    voy = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))["v"]
    vnames, abil = [], {}
    for v in voy:
        name = v["n"]
        vnames.append(name)
        for a in [v["pas"] or {}] + v["ab"]:
            n = (a.get("name") or "").strip()
            if not n or n in COMMON or n == name:
                continue
            if " " in n:  # single-word ability names are too often plain words
                abil.setdefault(n, set()).add(name)
    # Ability names shared by two Voyagers can't tell us which one is meant.
    abil = {n: next(iter(s)) for n, s in abil.items() if len(s) == 1}
    html = open(os.path.join(ROOT, "codex", "items.html"), encoding="utf-8").read()
    items = sorted(set(re.findall(r'"n":\s*"([^"]+)"', html)), key=len, reverse=True)
    return vnames, abil, items


def finder(names, flags=0):
    pats = [(n, re.compile(r"(?<![\w'])" + re.escape(n) + r"(?![\w])", flags)) for n in sorted(names, key=len, reverse=True)]

    def find(text):
        hits, taken = [], []
        for n, p in pats:
            for m in p.finditer(text):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                hits.append((m.start(), n))
        return hits
    return find


def classify_day(notes, vnames, abil, items):
    alias = {"Drone Druid": "The Drone Druid", "the Drone Druid": "The Drone Druid"}
    find_item = finder(items, re.I)
    find_voy = finder(list(vnames) + list(alias))
    find_abil = finder(abil)
    new, new_names, rest = [], set(), []
    for title, n in notes:
        m = NEW_RE.match(n)
        if m:
            text = re.sub(r"^New (\w+) on (?:DEV|the DEV BUILD)", r"New \1", n)
            text = re.sub(r"(New Voyagers?) from the DEV BUILD join", r"\1 join", text)
            kind = m.group(1).lower()
            if kind.startswith("voyager"):
                new_names.update(alias.get(x, x) for _, x in find_voy(n))
            elif kind.startswith("item"):
                new_names.update(x for _, x in find_item(n)[:1])
            new.append(text)
        elif JOIN_RE.match(n) and alias.get(JOIN_RE.match(n).group(1), JOIN_RE.match(n).group(1)) in vnames:
            new_names.add(alias.get(JOIN_RE.match(n).group(1), JOIN_RE.match(n).group(1)))
            new.append(n)
        else:
            rest.append((title, n))
    voy, itm, systems = {}, {}, []
    new_voy, new_itm = {}, {}
    adjust = re.compile(r"\(was |\bno longer\b|^(Fixed|Bug fix)\b|\bnow\b", re.I)
    for title, n in rest:
        if n.rstrip().endswith(":") and len(n) < 90:
            continue  # a lead-in line ("Buffs for ...:"); its items follow on their own lines
        ih = find_item(n)
        masked = n
        for pos, name in ih:
            masked = masked[:pos] + " " * len(name) + masked[pos + len(name):]
        ah = find_abil(masked)
        for pos, name in ah:
            masked = masked[:pos] + " " * len(name) + masked[pos + len(name):]
        vh = [(p, alias.get(x, x)) for p, x in find_voy(masked)] + [(p, abil[x]) for p, x in ah]
        vset = sorted({x for _, x in vh})
        iset = sorted({x for _, x in ih})
        # An entry can split a change across several sentences. Keep the
        # explicit section heading for lines with no names of their own.
        if not vh and not ih:
            section, _, name = title.partition(": ")
            if section == "New" and name in new_names:
                section = "Voyagers" if name in vnames else "Items"
            if section == "Voyagers" and alias.get(name, name) in vnames:
                vset = [alias.get(name, name)]
            elif section == "Items" and name:
                iset = [name]
        named = set(vset + iset)
        if named and named <= new_names:
            # About something released today: the release is its final form, so
            # drop adjustments and keep kit/feature text under the release.
            if adjust.search(n):
                continue
            if len(named) == 1:
                x = next(iter(named))
                (new_voy if x in vset else new_itm).setdefault(x, []).append(n)
            else:
                new.append(n)
            continue
        if named & new_names:
            systems.append(n)  # a general change that names a new release among others
            continue
        first_v = min((p for p, x in vh if x in vset), default=1e9)
        first_i = min((p for p, x in ih if x in iset), default=1e9)
        if vset and (not iset or first_v <= first_i) and len(vset) <= 3:
            for x in vset:
                voy.setdefault(x, []).append(n)
        elif iset and len(iset) <= 3:
            for x in iset:
                itm.setdefault(x, []).append(n)
        else:
            systems.append(n)
    # New section: each released Voyager and item under its own header, release line first.
    rel_voy, rel_itm, other = {}, {}, []
    for n in new:
        m = NEW_RE.match(n)
        kind = m.group(1).lower() if m else ""
        names = [alias.get(x, x) for _, x in find_voy(n)] if kind == "voyager" else [x for _, x in find_item(n)[:1]] if kind == "item" else []
        j = JOIN_RE.match(n)
        if not m and j:
            kind, names = "voyager", [alias.get(j.group(1), j.group(1))]
        if kind == "voyager" and len(set(names)) == 1 and names[0] in new_names:
            rel_voy.setdefault(names[0], []).insert(0, n)
        elif kind == "item" and names:
            rel_itm.setdefault(names[0], []).insert(0, n)
        else:
            other.append(n)
    for k, v in new_voy.items():
        rel_voy.setdefault(k, []).extend(v)
    for k, v in new_itm.items():
        rel_itm.setdefault(k, []).extend(v)
    order = lambda s: s.lower().removeprefix("the ")
    return {
        "new": {
            "voyagers": [{"name": k, "notes": rel_voy[k]} for k in rel_voy],
            "items": [{"name": k, "notes": rel_itm[k]} for k in rel_itm],
            "other": other,
        },
        "voyagers": [{"name": k, "notes": voy[k]} for k in sorted(voy, key=order)],
        "items": [{"name": k, "notes": itm[k]} for k in sorted(itm, key=str.lower)],
        "systems": systems,
    }


def main():
    with open(os.path.join(sys.argv[1], "data", "patch_notes.json"), encoding="utf-8") as f:
        data = json.load(f)
    entries, days = [], []
    for e in data.get("entries", []):
        date = str(e.get("date", ""))
        if date not in days:
            if len(days) == KEEP_DAYS:
                break
            days.append(date)
        entries.append({"date": date, "title": str(e.get("title", "")), "notes": [str(n) for n in e.get("notes", [])]})
    if not entries:
        sys.exit("No patch notes found; leaving the site as it is.")

    vnames, abil, items = load_names()
    grouped = []
    for e in entries:
        g = grouped[-1] if grouped and grouped[-1]["date"] == e["date"] else None
        if g is None:
            g = {"date": e["date"], "titles": [], "notes": []}
            grouped.append(g)
        if e["title"] and e["title"] not in g["titles"]:
            g["titles"].append(e["title"])
        lines = [n for n in e["notes"] if n] or ([e["title"]] if e["title"] else [])
        g["notes"].extend((e["title"], n) for n in lines)
    out = []
    for g in grouped:
        day = {"date": g["date"], "titles": g["titles"], "count": len(g["notes"])}
        day.update(classify_day(g["notes"], vnames, abil, items))
        out.append(day)
    for name, part in (("patch-notes-days.json", out), ("patch-notes-latest.json", out[:3])):
        with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
            json.dump(part, f, ensure_ascii=False)
    print("Wrote %d entries over %d days, newest: %s" % (len(entries), len(out), entries[0]["title"]))


if __name__ == "__main__":
    main()
