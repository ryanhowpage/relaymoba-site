# relaymoba.com

The website of The Relay, served by GitHub Pages at https://relaymoba.com.

- `index.html`: the page
- `voyagers.json`: the main-branch Voyager roster (id, name, class)
- `patch-notes-days.json`: LIVE patch notes from main `data/patch_notes.json` (the in-game notes file) as one list per day, sorted New (releases) / each Voyager / each item / Systems. `patch-notes-latest.json`: the newest 3 days, for the home page. Both from `tools/update_patch_notes.py`
- `patch-notes/`: Patch Notes page (home page shows the newest 3 days); renderer `assets/patch-notes.js` + `.css`
- `codex/`: Item Codex, Voyager Codex and Build Creator, rebuilt from main by `tools/codex/build_codex.py`
- `board/`: Strategy Board (map planner for Relay Prime, The Delta and The Spire; map art in `assets/board/`, captured top-down from the game)
- `privacy/`: what the game, accounts and website store and how to have it deleted. Keep it true when that changes. Linked from the footers, the launcher and Discord's developer portal, so don't move it
- `assets/`: trailer, map art, portraits, splash art, and the ability and item icons the codex pages use. In `assets/v/`, `<id>-tile.webp` (home page) and `<id>-splash.webp` (Voyager Codex) are made from the game's `art/splash` on every rebuild
- `assets/hero.jpg`, `poster.jpg`, `trailer-full-poster.jpg`, `mode-*.jpg`: taken by hand from the game (main menu scene and bot fights). Retake them when the game's look changes
- `assets/site.css`: the shared skin (the game's Lit Hull design system: palette, chamfered corners, nav, footer, buttons) and the game's logos, `assets/logo-lockup.svg` (nav, footer) and `assets/logo-stacked.svg` (home page), drawn by `tools/branding/gen.py` in the game repo. Every page loads it
- `tools/codex/restyle.py`: re-renders the three codex pages from the templates without the game, keeping their baked-in data (use after a style change)
- `assets/stream.js` + `.css`: Ryan's Twitch stream on the home page. The channel name is `data-channel` on `#stream` in `index.html`; empty hides the section

Only main-branch (LIVE) content goes here. BETA (DEV) content stays private.
