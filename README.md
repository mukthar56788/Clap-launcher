# 👏 Clap Launcher

Open your favourite browser tabs in Chrome with just a few claps!

---

## How It Works

1. Run the script
2. The app starts listening to your microphone automatically
3. Clap **3 times** within 1.5 seconds
4. Your tabs open in Chrome
5. The app closes itself

---

## Requirements

- Python 3.7+
- Google Chrome installed
- A working microphone

---

## Setup & Run

### 1. Clone the repo
```bash
git clone https://github.com/your-username/clap-launcher.git
cd clap-launcher
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run
```bash
python clap_launcher.py
```

---

## Configuration

When the app runs, you can:
- **Add / Remove URLs** — the tabs you want to open on clap
- **Sensitivity** — increase if claps aren't detected, decrease if it triggers on other sounds
- **Claps needed** — how many claps to trigger (default: 3)
- **Time window** — how many seconds all claps must fall within (default: 1.5s)

Settings are saved automatically to `clap_config.json` in the same folder, so your URLs and preferences persist across runs.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Tabs open in wrong browser | Make sure Chrome is installed in the default location |
| Claps not detected | Increase **Sensitivity** in the UI |
| Triggers on random noise | Decrease **Sensitivity** or increase **Claps needed** |
| Microphone not found | Check that your mic is connected and not blocked by another app |

### Linux — microphone permission
```bash
sudo apt install portaudio19-dev
pip install -r requirements.txt
```

### macOS — microphone permission
Go to **System Settings → Privacy & Security → Microphone** and allow Terminal (or your IDE).

### Windows — microphone permission
Go to **Settings → Privacy → Microphone** and allow the app.

---

## Files

```
clap-launcher/
├── clap_launcher.py    # Main script
├── requirements.txt    # Python dependencies
├── clap_config.json    # Auto-generated on first run (your saved settings)
└── README.md
```

---

## License

MIT — free to use and modify.
