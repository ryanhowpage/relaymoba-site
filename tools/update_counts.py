"""Write the Voyager count from voyagers.json into index.html.

Link previews and search engines read the page without running its scripts,
so the meta description, the share preview (og:description), the intro and
the facts bar carry the number as plain text. The page's script still
refreshes the visible numbers from voyagers.json, so the two never disagree
for long. Run from the repository root; the hourly content update calls it.
"""
import json
import re
import sys

with open("voyagers.json", encoding="utf-8") as f:
    voyagers = json.load(f)
if not isinstance(voyagers, list) or not voyagers:
    sys.exit("voyagers.json is empty; leaving index.html alone")
n = len(voyagers)

with open("index.html", encoding="utf-8") as f:
    html = f.read()
new = re.sub(r"\b\d+ Voyagers\b", f"{n} Voyagers", html)
new = re.sub(r'(<[^>]*class="vc"[^>]*>)\d+(</)', rf"\g<1>{n}\g<2>", new)
if new != html:
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(new)
    print(f"index.html now says {n} Voyagers")
else:
    print(f"index.html already says {n} Voyagers")
