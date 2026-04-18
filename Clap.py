"""
Clap Launcher — Open browser tabs with claps!
Requirements: pip install sounddevice numpy scipy

Changes:
  - Opens tabs in Chrome (not default browser)
  - Auto-starts listening on launch (no button click needed)
  - Auto-terminates after tabs are opened
"""

import tkinter as tk
from tkinter import messagebox
import threading
import json
import os
import sys
import time
import subprocess

try:
    import sounddevice as sd
    import numpy as np
    from scipy.signal import butter, sosfilt
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False


# ─── CONFIG FILE ─────────────────────────────────────────────────────────────
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clap_config.json")

DEFAULT_CONFIG = {
    "urls": [
        "https://www.google.com",
        "https://www.youtube.com",
        "https://www.github.com"
    ],
    "sensitivity": 0.5,
    "clap_count": 2,
    "window_sec": 1.5
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                cfg = json.load(f)
                for k, v in DEFAULT_CONFIG.items():
                    cfg.setdefault(k, v)
                return cfg
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


# ─── OPEN IN CHROME ──────────────────────────────────────────────────────────
def open_in_chrome(urls):
    """Open all URLs in Google Chrome."""
    # Common Chrome executable paths per OS
    chrome_paths = []

    if sys.platform.startswith("win"):
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ]
    elif sys.platform == "darwin":
        chrome_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ]
    else:  # Linux
        chrome_paths = [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
        ]

    chrome_exe = None
    for path in chrome_paths:
        if os.path.exists(path):
            chrome_exe = path
            break

    valid_urls = []
    for url in urls:
        u = url.strip()
        if u:
            if not u.startswith(("http://", "https://")):
                u = "https://" + u
            valid_urls.append(u)

    if not valid_urls:
        return

    if chrome_exe:
        try:
            subprocess.Popen([chrome_exe] + valid_urls)
            return
        except Exception:
            pass

    # Fallback: try 'google-chrome' or 'chromium' on PATH
    for cmd in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        try:
            subprocess.Popen([cmd] + valid_urls)
            return
        except FileNotFoundError:
            continue

    # Last resort: system default browser
    import webbrowser
    for u in valid_urls:
        webbrowser.open_new_tab(u)


# ─── CLAP DETECTOR ───────────────────────────────────────────────────────────
class ClapDetector:
    def __init__(self, on_claps, config):
        self.on_claps = on_claps
        self.config = config
        self.running = False
        self.thread = None
        self.clap_times = []
        self.last_clap = 0
        self.cooldown = 0.15
        self.SAMPLE_RATE = 44100
        self.BLOCK_SIZE = 512

    def _butter_highpass(self, cutoff=1000, fs=44100, order=4):
        nyq = fs / 2
        normal_cutoff = cutoff / nyq
        return butter(order, normal_cutoff, btype='high', output='sos')

    def _audio_callback(self, indata, frames, time_info, status):
        if not self.running:
            return

        sos = self._butter_highpass()
        filtered = sosfilt(sos, indata[:, 0])

        rms = float(np.sqrt(np.mean(filtered ** 2)))
        threshold = 0.01 + (1.0 - self.config["sensitivity"]) * 0.08

        now = time.time()

        if rms > threshold and (now - self.last_clap) > self.cooldown:
            self.last_clap = now
            self.clap_times.append(now)
            window = self.config["window_sec"]
            self.clap_times = [t for t in self.clap_times if now - t <= window]

            if len(self.clap_times) >= self.config["clap_count"]:
                self.clap_times = []
                self.on_claps()

    def start(self):
        if self.running:
            return
        self.running = True
        self.clap_times = []

        def run():
            with sd.InputStream(
                samplerate=self.SAMPLE_RATE,
                blocksize=self.BLOCK_SIZE,
                channels=1,
                callback=self._audio_callback
            ):
                while self.running:
                    time.sleep(0.05)

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False


# ─── GUI ─────────────────────────────────────────────────────────────────────
class ClapLauncherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Clap Launcher")
        self.root.geometry("420x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#f8f8f6")

        self.config = load_config()
        self.detector = None
        self.listening = False
        self.flash_job = None
        self._tabs_opened = False   # guard: open tabs only once

        self._build_ui()

        # ── Auto-start listening immediately ──────────────────────
        if AUDIO_AVAILABLE:
            self.root.after(300, self.start_listening)
        else:
            messagebox.showerror("Missing packages",
                "Please install required packages:\n\n"
                "pip install sounddevice numpy scipy")

    def _build_ui(self):
        PAD = 16
        BG = "#f8f8f6"
        CARD = "#ffffff"
        ACCENT = "#5347b5"
        BORDER = "#e0dfd8"

        root = self.root

        # ── Header ──────────────────────────────────────────────────
        header = tk.Frame(root, bg=ACCENT)
        header.pack(fill="x")
        tk.Label(header, text="👏  Clap Launcher", font=("Helvetica", 17, "bold"),
                 bg=ACCENT, fg="white", pady=14).pack()
        clap_count = self.config["clap_count"]
        tk.Label(header, text=f"Clap {clap_count} times to open your favourite tabs",
                 font=("Helvetica", 10), bg=ACCENT, fg="#d0cdf7", pady=2).pack()
        tk.Frame(header, height=4, bg=ACCENT).pack()

        # ── Status pill ─────────────────────────────────────────────
        status_frame = tk.Frame(root, bg=BG)
        status_frame.pack(pady=(18, 4))

        self.status_canvas = tk.Canvas(status_frame, width=14, height=14,
                                       bg=BG, highlightthickness=0)
        self.status_canvas.pack(side="left", padx=(0, 6))
        self.status_dot = self.status_canvas.create_oval(2, 2, 12, 12, fill="#ccc", outline="")

        self.status_label = tk.Label(status_frame, text="Starting...",
                                     font=("Helvetica", 11), bg=BG, fg="#888")
        self.status_label.pack(side="left")

        # ── URLs card ───────────────────────────────────────────────
        card = tk.Frame(root, bg=CARD, relief="flat",
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(padx=PAD, fill="x")

        tk.Label(card, text="Tabs to open on clap",
                 font=("Helvetica", 11, "bold"), bg=CARD, fg="#333",
                 anchor="w").pack(anchor="w", padx=14, pady=(12, 4))

        list_frame = tk.Frame(card, bg=CARD)
        list_frame.pack(padx=14, fill="x")

        scrollbar = tk.Scrollbar(list_frame, orient="vertical")
        self.url_listbox = tk.Listbox(list_frame, height=6, font=("Helvetica", 10),
                                       yscrollcommand=scrollbar.set,
                                       selectmode="single", bg=CARD,
                                       bd=1, relief="solid",
                                       highlightcolor=ACCENT,
                                       selectbackground="#e8e6fa",
                                       selectforeground="#333",
                                       activestyle="none")
        scrollbar.config(command=self.url_listbox.yview)
        self.url_listbox.pack(side="left", fill="x", expand=True)
        scrollbar.pack(side="right", fill="y")

        for url in self.config["urls"]:
            self.url_listbox.insert("end", url)

        entry_row = tk.Frame(card, bg=CARD)
        entry_row.pack(padx=14, pady=(6, 4), fill="x")

        self.url_entry = tk.Entry(entry_row, font=("Helvetica", 10),
                                   bd=1, relief="solid", fg="#333")
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.url_entry.bind("<Return>", lambda e: self.add_url())

        tk.Button(entry_row, text="Add", font=("Helvetica", 9, "bold"),
                  bg=ACCENT, fg="white", activebackground="#3f35a0", bd=0,
                  padx=10, pady=4, cursor="hand2", relief="flat",
                  command=self.add_url).pack(side="left", padx=(6, 0))

        tk.Button(entry_row, text="Remove", font=("Helvetica", 9),
                  bg="#ececec", fg="#555", bd=0, padx=10, pady=4,
                  cursor="hand2", relief="flat",
                  command=self.remove_url).pack(side="left", padx=(4, 0))

        tk.Frame(card, height=10, bg=CARD).pack()

        # ── Settings card ───────────────────────────────────────────
        card2 = tk.Frame(root, bg=CARD, relief="flat",
                         highlightthickness=1, highlightbackground=BORDER)
        card2.pack(padx=PAD, pady=(12, 0), fill="x")

        tk.Label(card2, text="Settings", font=("Helvetica", 11, "bold"),
                 bg=CARD, fg="#333", anchor="w").pack(anchor="w", padx=14, pady=(12, 6))

        def slider_row(parent, label, from_, to_, resolution, var, fmt):
            row = tk.Frame(parent, bg=CARD)
            row.pack(padx=14, pady=3, fill="x")
            tk.Label(row, text=label, font=("Helvetica", 10), bg=CARD, fg="#555",
                     width=18, anchor="w").pack(side="left")
            val_lbl = tk.Label(row, text=fmt(var.get()), font=("Helvetica", 10, "bold"),
                               bg=CARD, fg="#333", width=5, anchor="e")
            val_lbl.pack(side="right")
            def on_change(v, lbl=val_lbl, f=fmt):
                lbl.config(text=f(float(v)))
                self._save_settings()
            sl = tk.Scale(row, from_=from_, to=to_, resolution=resolution,
                          orient="horizontal", variable=var, showvalue=False,
                          bg=CARD, troughcolor="#e0dfd8", activebackground=ACCENT,
                          highlightthickness=0, bd=0, command=on_change)
            sl.pack(side="left", fill="x", expand=True, padx=(0, 8))
            return sl

        self.sens_var = tk.DoubleVar(value=self.config["sensitivity"])
        self.count_var = tk.IntVar(value=self.config["clap_count"])
        self.window_var = tk.DoubleVar(value=self.config["window_sec"])

        slider_row(card2, "Sensitivity", 0.1, 1.0, 0.05, self.sens_var,
                   lambda v: f"{v:.0%}")
        slider_row(card2, "Claps needed", 2, 6, 1, self.count_var,
                   lambda v: f"{int(v)}")
        slider_row(card2, "Time window (s)", 0.5, 3.0, 0.1, self.window_var,
                   lambda v: f"{v:.1f}s")

        tk.Frame(card2, height=10, bg=CARD).pack()

        # ── Footer ──────────────────────────────────────────────────
        tk.Label(root, text="Listening automatically • Opens in Chrome • Exits after clap",
                 font=("Helvetica", 9), bg=BG, fg="#aaa").pack(pady=(14, 2))

    # ── Actions ─────────────────────────────────────────────────────────────
    def start_listening(self):
        if not AUDIO_AVAILABLE:
            return
        self.listening = True
        self.status_label.config(text="Listening for claps...", fg="#2a9d5c")
        self.status_canvas.itemconfig(self.status_dot, fill="#2a9d5c")

        self._sync_config()
        self.detector = ClapDetector(
            on_claps=self._on_clap_detected,
            config=self.config
        )
        self.detector.start()

    def stop_listening(self):
        self.listening = False
        if self.detector:
            self.detector.stop()
            self.detector = None

    def _on_clap_detected(self):
        if self._tabs_opened:
            return                          # already handled, ignore extra triggers
        self._tabs_opened = True

        urls = self.config["urls"]
        if not urls:
            return

        # Update UI on main thread, then quit
        self.root.after(0, self._flash_and_quit, urls)

    def _flash_and_quit(self, urls):
        self.status_label.config(text="👏  Claps detected! Opening tabs...", fg="#5347b5")
        self.status_canvas.itemconfig(self.status_dot, fill="#5347b5")

        # Open tabs in Chrome
        open_in_chrome(urls)

        # Stop detector and quit after a brief visual pause
        self.stop_listening()
        self.root.after(1500, self.root.destroy)

    def add_url(self):
        url = self.url_entry.get().strip()
        if url:
            self.url_listbox.insert("end", url)
            self.url_entry.delete(0, "end")
            self._sync_config()
            save_config(self.config)

    def remove_url(self):
        sel = self.url_listbox.curselection()
        if sel:
            self.url_listbox.delete(sel[0])
            self._sync_config()
            save_config(self.config)

    def _sync_config(self):
        self.config["urls"] = list(self.url_listbox.get(0, "end"))
        self.config["sensitivity"] = round(self.sens_var.get(), 2)
        self.config["clap_count"] = self.count_var.get()
        self.config["window_sec"] = round(self.window_var.get(), 1)
        if self.detector:
            self.detector.config = self.config

    def _save_settings(self):
        self._sync_config()
        save_config(self.config)


# ─── MAIN ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = ClapLauncherApp(root)
    root.mainloop()