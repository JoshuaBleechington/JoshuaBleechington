# The box: tonight's sheet with nobody clicking

The Super Model page works everything out in a browser, from the files the runs write. On a machine left on (the old laptop)
`build_sheet.js` does the clicking: a hidden browser opens the built page, puts back what the page knew, loads the new files the
way Load slate does, puts the night's games on the card (Fill form, Add to card), and writes the sheet: the same file the Phone
button saves, one page with no script, the cards under every pick.

    node box/build_sheet.js --state C:\Automation\supermodel\state.json --date 2026-12-02 --out C:\Automation\supermodel\sheet.html nba-slate-2026-12-02.json odds-2026-12-02.json nba-props-2026-12-02.json

- **The state file** is the page's own backup (Save a backup file). Seed it once from the page you use now. Every build reads it and
  writes it back, with the one before kept as `state.prev.json`. A bet marked on another machine is not in it until that machine's
  backup is the state.
- **The files** are what `slate.py` wrote, in any order: grade, slate, odds, splits, early, props, closing props. A game with no line
  yet waits for the odds file. A game already on the card is not added twice; a graded row is never touched.
- **What it prints**: one line of JSON (the sheet's lines, the prop panels and game cards in it, what each file's load said, what was
  added, the seconds). Exit 0 a sheet was written, 2 nothing on the board for the date, 1 anything else.
- **Needs**: Node, and Playwright with its Chromium (`npm install playwright`, `npx playwright install chromium`). The runs need
  Python only.

The page's side of it is `window.superModelSheet(date)` in `web/phone.engine.js`: the sheet's text for a date, nothing saved.

Tested 2 Dec 2026 on the user's own data: from the pre-game backup of 2 Dec the sheet has 38 lines, 25 prop panels and 11 game
cards in 14 seconds, opens at phone width with no script and no error, and the state comes back unchanged; from the backup of the
morning plus a fresh `slate.py nba` file (55 seconds, free) and the night's lines, the eleven games go on the card with the same
44 picks the user's own page logged.

Still to build: the runner that calls `slate.py` and then this (a cheap refresh and a full one), the small server with the button,
the timer, the pings.
