# relaymoba.com

The website of The Relay, served by GitHub Pages at https://relaymoba.com.

- `index.html`: the page
- `voyagers.json`: the main-branch Voyager roster, lore and kits
- `patch-notes.json`: LIVE patch notes from main `data/patch_notes.json` (the in-game notes file); `patch-notes-days.json`: the same notes as one list per day, sorted New (releases) / each Voyager / each item / Systems. Both from `tools/update_patch_notes.py`, hourly
- `patch-notes/`: Patch Notes page (home page shows the newest 3 days); renderer `assets/patch-notes.js` + `.css`
- `codex/`: Item Codex, Voyager Codex and Build Creator, rebuilt from main by `tools/codex/build_codex.py`
- `board/`: Strategy Board (map planner for Relay Prime, The Delta and The Spire; map art in `assets/board/`, captured top-down from the game)
- `privacy/`: what the game, accounts and website store and how to have it deleted. Keep it true when that changes. Linked from the footers, the launcher and Discord's developer portal, so don't move it
- `assets/`: trailer, map art, portraits, models and ability icons
- `assets/site.css`: the shared skin (the game's Lit Hull design system: palette, chamfered corners, nav, footer, buttons) and the game's logos, `assets/logo-lockup.svg` (nav, footer) and `assets/logo-stacked.svg` (home page), drawn by `tools/branding/gen.py` in the game repo. Every page loads it
- `tools/codex/restyle.py`: re-renders the three codex pages from the templates without the game, keeping their baked-in data (use after a style change)
- `assets/stream.js` + `.css`: Ryan's Twitch stream on the home page. The channel name is `data-channel` on `#stream` in `index.html`; empty hides the section

Only main-branch (LIVE) content goes here. BETA (DEV) content stays private.
