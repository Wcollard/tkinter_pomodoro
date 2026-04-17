# PRD — Pomodoro Tkinter App

## Original Problem Statement
Build a Python tkinter app with a pomodoro timer defaulting to 25 minutes but adjustable, and which allows you to put in your goals next to each timed session.

## User Choices (confirmed)
- Short break: 5 min, Long break: 15 min after every 4 focus sessions
- Save completed sessions to local history (reviewable)
- Sound cue for last 5 seconds countdown, and sound to start the session
- Light theme

## Architecture
- Single-file Python 3 Tkinter app at `/app/pomodoro_app/pomodoro.py`
- Timer runs in a daemon thread; UI updates via `root.after`
- Cross-platform sound: `winsound.Beep` on Windows, terminal bell elsewhere
- History persisted to `history.json` next to script (JSON array of session entries)

## Implemented (2026-01)
- Adjustable Focus (default 25), Short break (5), Long break (15), and "Long every" N sessions (default 4)
- Goal input bound to each focus session; saved with completed sessions
- Start / Pause / Resume / Reset / Skip controls
- Auto-advance: work → short/long break → work
- Start beep, per-second countdown beep for last 5 seconds, completion beep
- Light-themed UI with tomato accent, session badge, session progress text
- History list with timestamp, duration, goal; clear-history button
- Local JSON persistence (`history.json`)

## Verification
- Python lint: clean
- Headless Xvfb test: 4 work+break cycles trigger long break correctly; duration adjustment while idle updates remaining; history persisted
- UI screenshot visually verified (light theme, legible contrast, all controls present)

## Backlog / Future Enhancements (P1/P2)
- P1: Per-session notes (not just goal) + completion status
- P1: Daily/weekly summary view of focus minutes
- P2: Desktop notifications (plyer) instead of blocking messagebox
- P2: Custom sound file support
- P2: Keyboard shortcuts (Space=start/pause, R=reset)
- P2: Export history to CSV

## Next Action Items
- User to run `python3 pomodoro.py` from `/app/pomodoro_app` to try the app
- Gather feedback on sound volume/pitch and whether they'd like notification popups replaced with toast-style overlays
