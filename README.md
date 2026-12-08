# relaymoba.com

The Ryan's Relay website, served by GitHub Pages at https://relaymoba.com.

- `index.html`: the page
- `voyagers.json`: the main-branch Voyager roster, lore and kits
- `patch-notes.json` / `patch-notes-dev.json`: LIVE (main `data/patch_notes.json`) and DEV (`beta/nebula-touched` `data/patch_notes_beta.json`) patch notes, the same files the in-game Patch Notes screen reads, refreshed hourly by `tools/update_patch_notes.py`
- `patch-notes/`: Patch Notes page with LIVE and DEV tabs, one combined list per day (the home page shows the newest 3 LIVE days)
- `codex/`: Item Codex, Voyager Codex and Build Creator, rebuilt from main by `tools/codex/build_codex.py`
- `board/`: Strategy Board (map planner for Relay Prime, The Delta and The Spire; map art in `assets/board/`, captured top-down from the game)
- `assets/`: trailer, map art, portraits, models and ability icons

Only main-branch (LIVE) content goes here, except the DEV tab of the Patch Notes page, which shows the DEV patch notes text only.
