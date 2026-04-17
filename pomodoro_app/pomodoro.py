"""
Pomodoro Timer - Tkinter desktop app
Features:
- Adjustable work (default 25), short break (5), long break (15) durations
- Auto long break after every 4 completed work sessions
- Goal text tied to each work session
- Countdown beeps for last 5 seconds + start beep
- Local JSON history of completed sessions
"""

import json
import os
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

# Cross-platform sound
try:
    import winsound  # Windows

    def _beep(freq=880, dur=150):
        try:
            winsound.Beep(freq, dur)
        except Exception:
            print("\a", end="", flush=True)
except ImportError:
    def _beep(freq=880, dur=150):
        # macOS / Linux: terminal bell
        print("\a", end="", flush=True)


HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.json")

# Light theme palette
BG = "#F7F5EF"          # warm off-white
SURFACE = "#FFFFFF"
INK = "#1F2328"         # near-black text
MUTED = "#6B7280"
ACCENT = "#D94F30"      # tomato (pomodoro!)
ACCENT_DARK = "#B23E23"
OK = "#2F855A"
BORDER = "#E5E1D6"

MODES = {
    "work": {"label": "Focus", "color": ACCENT},
    "short": {"label": "Short Break", "color": "#2B6CB0"},
    "long": {"label": "Long Break", "color": "#2F855A"},
}


class PomodoroApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pomodoro")
        self.root.configure(bg=BG)
        self.root.geometry("720x640")
        self.root.minsize(640, 600)

        # State
        self.work_min = tk.IntVar(value=25)
        self.short_min = tk.IntVar(value=5)
        self.long_min = tk.IntVar(value=15)
        self.sessions_before_long = tk.IntVar(value=4)

        self.mode = "work"          # work | short | long
        self.remaining = self.work_min.get() * 60
        self.running = False
        self.timer_thread = None
        self.stop_flag = threading.Event()
        self.completed_work_sessions = 0
        self.last_beep_second = None  # avoid double-beeping same second

        self.goal_var = tk.StringVar()
        self.session_start_ts = None

        self.history = self._load_history()

        self._build_ui()
        self._refresh_timer_label()
        self._refresh_history_list()

    # ---------- persistence ----------
    def _load_history(self):
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []

    def _save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except OSError as e:
            messagebox.showerror("History Error", f"Could not save history: {e}")

    # ---------- UI ----------
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TSpinbox", fieldbackground=SURFACE, background=SURFACE)

        # Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 8))

        tk.Label(
            header, text="POMODORO", bg=BG, fg=INK,
            font=("Helvetica", 22, "bold"), anchor="w",
        ).pack(side="left")

        self.mode_badge = tk.Label(
            header, text=MODES[self.mode]["label"].upper(),
            bg=MODES[self.mode]["color"], fg="white",
            font=("Helvetica", 10, "bold"), padx=12, pady=4,
        )
        self.mode_badge.pack(side="right")

        # Card: timer
        card = tk.Frame(self.root, bg=SURFACE, highlightbackground=BORDER,
                        highlightthickness=1)
        card.pack(fill="x", padx=28, pady=12)

        self.time_label = tk.Label(
            card, text="25:00", bg=SURFACE, fg=INK,
            font=("Helvetica", 72, "bold"),
        )
        self.time_label.pack(pady=(24, 4))

        self.session_info = tk.Label(
            card, text="Session 1 • 0/4 until long break",
            bg=SURFACE, fg=MUTED, font=("Helvetica", 11),
        )
        self.session_info.pack(pady=(0, 18))

        # Goal input
        goal_row = tk.Frame(card, bg=SURFACE)
        goal_row.pack(fill="x", padx=24, pady=(0, 18))
        tk.Label(goal_row, text="Goal for this session",
                 bg=SURFACE, fg=MUTED, font=("Helvetica", 10, "bold"),
                 anchor="w").pack(fill="x")
        self.goal_entry = tk.Entry(
            goal_row, textvariable=self.goal_var,
            font=("Helvetica", 13), bg="#FBFAF5", fg=INK,
            relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT,
            insertbackground=INK,
        )
        self.goal_entry.pack(fill="x", ipady=8, pady=(6, 0))

        # Controls
        ctrl = tk.Frame(card, bg=SURFACE)
        ctrl.pack(pady=(0, 22))

        self.start_btn = tk.Button(
            ctrl, text="START", command=self.toggle_start,
            bg=ACCENT, fg="white", font=("Helvetica", 12, "bold"),
            activebackground=ACCENT_DARK, activeforeground="white",
            relief="flat", padx=28, pady=10, cursor="hand2",
        )
        self.start_btn.pack(side="left", padx=6)

        self.reset_btn = tk.Button(
            ctrl, text="RESET", command=self.reset_timer,
            bg=SURFACE, fg=INK, font=("Helvetica", 12, "bold"),
            activebackground=BORDER, relief="solid", bd=1,
            padx=22, pady=10, cursor="hand2",
        )
        self.reset_btn.pack(side="left", padx=6)

        self.skip_btn = tk.Button(
            ctrl, text="SKIP", command=self.skip_session,
            bg=SURFACE, fg=MUTED, font=("Helvetica", 12, "bold"),
            activebackground=BORDER, relief="solid", bd=1,
            padx=22, pady=10, cursor="hand2",
        )
        self.skip_btn.pack(side="left", padx=6)

        # Settings row
        settings = tk.Frame(self.root, bg=BG)
        settings.pack(fill="x", padx=28, pady=(4, 4))
        tk.Label(settings, text="Durations (minutes)", bg=BG, fg=MUTED,
                 font=("Helvetica", 10, "bold")).pack(anchor="w")

        spin_row = tk.Frame(settings, bg=BG)
        spin_row.pack(fill="x", pady=(6, 0))

        self._make_spin(spin_row, "Focus", self.work_min, 1, 180)
        self._make_spin(spin_row, "Short break", self.short_min, 1, 60)
        self._make_spin(spin_row, "Long break", self.long_min, 1, 90)
        self._make_spin(spin_row, "Long every", self.sessions_before_long, 2, 10)

        # History
        hist_frame = tk.Frame(self.root, bg=BG)
        hist_frame.pack(fill="both", expand=True, padx=28, pady=(16, 20))

        hist_header = tk.Frame(hist_frame, bg=BG)
        hist_header.pack(fill="x")
        tk.Label(hist_header, text="History", bg=BG, fg=INK,
                 font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Button(hist_header, text="Clear",
                  command=self.clear_history,
                  bg=BG, fg=MUTED, font=("Helvetica", 9, "bold"),
                  relief="flat", cursor="hand2",
                  activebackground=BG).pack(side="right")

        list_wrap = tk.Frame(hist_frame, bg=SURFACE,
                             highlightbackground=BORDER, highlightthickness=1)
        list_wrap.pack(fill="both", expand=True, pady=(8, 0))

        self.history_list = tk.Listbox(
            list_wrap, bg=SURFACE, fg=INK,
            font=("Helvetica", 11), relief="flat", bd=0,
            highlightthickness=0, selectbackground="#FDECE7",
            selectforeground=INK, activestyle="none",
        )
        self.history_list.pack(side="left", fill="both", expand=True,
                               padx=8, pady=8)
        sb = tk.Scrollbar(list_wrap, orient="vertical",
                          command=self.history_list.yview)
        sb.pack(side="right", fill="y")
        self.history_list.config(yscrollcommand=sb.set)

    def _make_spin(self, parent, label, var, lo, hi):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(side="left", padx=(0, 16))
        tk.Label(wrap, text=label, bg=BG, fg=INK,
                 font=("Helvetica", 10)).pack(anchor="w")
        spin = tk.Spinbox(
            wrap, from_=lo, to=hi, textvariable=var, width=6,
            font=("Helvetica", 11), bg=SURFACE, fg=INK,
            relief="flat", highlightthickness=1,
            highlightbackground=BORDER, buttonbackground=SURFACE,
            command=self._on_duration_change,
        )
        spin.pack(pady=(4, 0))
        var.trace_add("write", lambda *_: self._on_duration_change())

    # ---------- logic ----------
    def _duration_for(self, mode):
        if mode == "work":
            return max(1, self.work_min.get()) * 60
        if mode == "short":
            return max(1, self.short_min.get()) * 60
        return max(1, self.long_min.get()) * 60

    def _on_duration_change(self):
        # Only reset the remaining time if timer isn't running
        if not self.running:
            try:
                self.remaining = self._duration_for(self.mode)
                self._refresh_timer_label()
            except tk.TclError:
                pass

    def _refresh_timer_label(self):
        m, s = divmod(max(0, self.remaining), 60)
        self.time_label.config(text=f"{m:02d}:{s:02d}")
        total_sessions = self.completed_work_sessions + 1 if self.mode == "work" else self.completed_work_sessions
        cycle = self.sessions_before_long.get()
        progress = self.completed_work_sessions % cycle
        self.session_info.config(
            text=f"Session {total_sessions} • {progress}/{cycle} until long break"
        )
        self.mode_badge.config(
            text=MODES[self.mode]["label"].upper(),
            bg=MODES[self.mode]["color"],
        )
        self.time_label.config(fg=MODES[self.mode]["color"])

    def toggle_start(self):
        if self.running:
            self.pause_timer()
        else:
            self.start_timer()

    def start_timer(self):
        if self.remaining <= 0:
            self.remaining = self._duration_for(self.mode)

        self.running = True
        self.stop_flag.clear()
        self.last_beep_second = None
        self.start_btn.config(text="PAUSE", bg="#374151")
        if self.mode == "work" and self.session_start_ts is None:
            self.session_start_ts = datetime.now().isoformat(timespec="seconds")

        # Start beep
        threading.Thread(target=lambda: _beep(1000, 200), daemon=True).start()

        self.timer_thread = threading.Thread(target=self._run_timer, daemon=True)
        self.timer_thread.start()

    def pause_timer(self):
        self.running = False
        self.stop_flag.set()
        self.start_btn.config(text="RESUME", bg=ACCENT)

    def reset_timer(self):
        self.running = False
        self.stop_flag.set()
        self.remaining = self._duration_for(self.mode)
        self.session_start_ts = None
        self.start_btn.config(text="START", bg=ACCENT)
        self._refresh_timer_label()

    def skip_session(self):
        self.running = False
        self.stop_flag.set()
        # Advance as if session finished but don't log incomplete work
        self._advance_mode(completed=False)

    def _run_timer(self):
        # Sleep in small increments to allow stop_flag checks
        while self.remaining > 0 and not self.stop_flag.is_set():
            # Countdown beep for last 5 seconds
            if 1 <= self.remaining <= 5 and self.last_beep_second != self.remaining:
                self.last_beep_second = self.remaining
                threading.Thread(
                    target=lambda: _beep(700, 120), daemon=True
                ).start()
            time.sleep(1)
            if self.stop_flag.is_set():
                return
            self.remaining -= 1
            # Schedule UI update on main thread
            self.root.after(0, self._refresh_timer_label)

        if self.remaining <= 0 and not self.stop_flag.is_set():
            self.root.after(0, self._on_session_complete)

    def _on_session_complete(self):
        self.running = False
        # End-of-session beep
        threading.Thread(target=lambda: _beep(1200, 400), daemon=True).start()

        if self.mode == "work":
            entry = {
                "goal": self.goal_var.get().strip() or "(no goal)",
                "duration_min": self.work_min.get(),
                "started_at": self.session_start_ts or datetime.now().isoformat(timespec="seconds"),
                "completed_at": datetime.now().isoformat(timespec="seconds"),
            }
            self.history.insert(0, entry)
            self._save_history()
            self._refresh_history_list()
            self.completed_work_sessions += 1
            self.session_start_ts = None

        self._advance_mode(completed=True)

    def _advance_mode(self, completed: bool):
        if self.mode == "work":
            cycle = max(1, self.sessions_before_long.get())
            if self.completed_work_sessions > 0 and self.completed_work_sessions % cycle == 0:
                self.mode = "long"
            else:
                self.mode = "short"
        else:
            self.mode = "work"
            self.goal_var.set("")  # clear goal for next focus block

        self.remaining = self._duration_for(self.mode)
        self.start_btn.config(text="START", bg=ACCENT)
        self._refresh_timer_label()

        if completed:
            messagebox.showinfo(
                "Session complete",
                f"Next up: {MODES[self.mode]['label']} ({self.remaining // 60} min)",
            )

    # ---------- history ----------
    def _refresh_history_list(self):
        self.history_list.delete(0, tk.END)
        if not self.history:
            self.history_list.insert(tk.END, "  No sessions yet. Complete a focus block to see it here.")
            self.history_list.itemconfig(0, fg=MUTED)
            return
        for item in self.history:
            when = item.get("completed_at", "")[:16].replace("T", " ")
            goal = item.get("goal", "")
            dur = item.get("duration_min", "")
            self.history_list.insert(tk.END, f"  {when}   •   {dur} min   •   {goal}")

    def clear_history(self):
        if not self.history:
            return
        if messagebox.askyesno("Clear history", "Delete all session history?"):
            self.history = []
            self._save_history()
            self._refresh_history_list()


def main():
    root = tk.Tk()
    PomodoroApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
