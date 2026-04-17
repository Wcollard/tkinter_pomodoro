# Pomodoro Timer (Tkinter)

A clean, light-themed desktop Pomodoro app built with Python's standard library.

## Features
- Adjustable focus (default **25 min**), short break (**5 min**), and long break (**15 min**) durations
- Automatic **long break after every 4** completed focus sessions (adjustable)
- **Goal input** tied to each focus session — saved alongside completed sessions
- **Sound cues**: beep on session start, countdown beeps for the last **5 seconds**, and a longer tone at session end
- **History** of completed focus sessions persisted to `history.json` (next to the script)
- Start / Pause / Resume / Reset / Skip controls

## Run

Requires Python 3.8+ (Tkinter ships with the standard Python installer on Windows and macOS; on Linux install `python3-tk`).

```bash
python3 pomodoro.py
```

## Files
- `pomodoro.py` — the app
- `history.json` — created automatically after your first completed focus session

## Notes
- On Windows, beeps use `winsound.Beep`. On macOS/Linux the terminal bell is used — if you don't hear anything, make sure your terminal's bell is enabled or run the app from a terminal window.
