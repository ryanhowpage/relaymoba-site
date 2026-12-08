# relaymoba.com

The Ryan's Relay website, served by GitHub Pages at https://relaymoba.com.

- `index.html`: the page
- `voyagers.json`: the main-branch Voyager roster, lore and kits
- `patch-notes.json`: LIVE patch notes from main `data/patch_notes.json` (the in-game notes file); `patch-notes-days.json`: the same notes as one list per day, sorted New (releases) / each Voyager / each item / Systems. Both from `tools/update_patch_notes.py`, hourly
- `patch-notes/`: Patch Notes page (home page shows the newest 3 days); renderer `assets/patch-notes.js` + `.css`
- `codex/`: Item Codex, Voyager Codex and Build Creator, rebuilt from main by `tools/codex/build_codex.py`
- `board/`: Strategy Board (map planner for Relay Prime, The Delta and The Spire; map art in `assets/board/`, captured top-down from the game)
- `assets/`: trailer, map art, portraits, models and ability icons

Only main-branch (LIVE) content goes here. BETA (DEV) content stays private.
