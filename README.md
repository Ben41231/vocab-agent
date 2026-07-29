# 📚 Vocab Agent

**Turn any word you read into a word you know — without leaving whatever you're doing.**

Highlight an English word anywhere on macOS, press a hotkey, and it's saved to
your personal vocabulary list with an instant definition and German
translation. Build a daily streak, get quizzed on your own words, and review
with a set of built-in games — all running 100% locally on your machine.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform: macOS](https://img.shields.io/badge/platform-macOS-lightgrey.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![100%25 Local](https://img.shields.io/badge/data-100%25%20local-success.svg)

<!-- TODO: demo GIF walkthrough of Dashboard / Quiz / Games goes here -->

---

## Why

Most vocab apps ask you to sit down and study a deck of flashcards someone
else made. Vocab Agent flips that: every word on your list is a word *you*
actually encountered, in the wild, while reading something you cared about.
The friction to capture it is one keystroke.

## ✨ Features

- **One hotkey, anywhere** — `Cmd+Ctrl+Option+V` grabs your current text
  selection in any app and adds it to your list with a definition and
  translation looked up automatically.
- **Daily streak** — a 90-day activity heatmap and a 🔥 streak counter that
  keeps you honest.
- **Sentence quiz** — write a sentence using words pulled from your own list;
  rule-based grading checks you actually used the word, not an AI guessing
  whether you "sound right."
- **Built-in games** — Flashcards, Wordle, and Connections, all generated
  from your own vocabulary instead of a fixed puzzle bank.
- **Menu bar native** — always-on, shows your live streak and daily progress
  at a glance, pauses with one click.
- **Private by design** — see below.

## 🔒 Private by design

The server binds to `127.0.0.1` only — it is never reachable from your
network, let alone the internet. There's no account, no login, no analytics,
no telemetry, and no cloud sync. Your word list lives in a SQLite file on
your own disk and never leaves it. The only network calls are outbound
lookups to two free, keyless APIs (a dictionary and a translator) for words
you add — nothing about you or your list is ever sent anywhere.

## 🚀 Quick start

```bash
git clone https://github.com/Ben41231/vocab-agent.git
cd vocab-agent
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config.example.json config.json
scripts/install.sh
```

`install.sh` sets up two LaunchAgents so the server and menu bar app start
automatically at login. On first use of the hotkey, macOS will prompt you to
grant **Accessibility** permission — see [Permissions](#-macos-permissions-youll-need)
below if it doesn't prompt automatically.

Then open **http://127.0.0.1:8877** for the dashboard.

Prefer to run it manually instead of installing LaunchAgents?

```bash
scripts/start_server.sh    # in one terminal
scripts/start_menubar.sh   # in another
```

To remove the LaunchAgents later: `scripts/uninstall.sh`.

## 🔑 macOS permissions you'll need

The menu bar app simulates `Cmd+C` to grab your text selection and listens
for a global hotkey — both require macOS **Accessibility** permission.

1. Press the hotkey once — macOS should prompt automatically.
2. If it doesn't, go to **System Settings → Privacy & Security → Accessibility**,
   click **+**, and add the Python binary the app actually runs as:
   ```
   /Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app
   ```
   (Apps that use AppKit, like this one's menu bar, get relaunched through this
   framework stub — granting `.venv/bin/python` directly won't work.)
3. If it still doesn't take effect, a full restart resolves it — macOS
   sometimes only applies newly-granted Accessibility trust to processes
   started after a reboot.

## 🖱️ Usage

| Where | What |
|---|---|
| **Hotkey** | `Cmd+Ctrl+Option+V` anywhere — highlight a word, press it, done. Configurable in `config.json` (`hotkey.keycode`). |
| **Menu bar** | Shows `🔥<streak> · <words today>/<goal>`. Open the dashboard, pause capture, or quit from here. |
| **Dashboard tab** | Today's progress, streak, and a 90-day activity heatmap. |
| **Words tab** | Your full list, searchable. |
| **Quiz tab** | Write a sentence for each of today's random words. Required daily to keep your streak alive. |
| **Games tab** | Flashcards, Wordle, and Connections — all built from your own word list. |

## ⚙️ Configuration

All settings live in `config.json` (copy it from `config.example.json`):

| Key | Default | Meaning |
|---|---|---|
| `port` | `8877` | Local server port |
| `daily_word_goal` | `10` | New words tracked toward the dashboard's daily goal |
| `daily_sentence_goal` | `5` | Sentences required in the daily quiz to keep your streak |
| `reminder_time` | `"20:00"` | When to send a notification if the quiz isn't done yet |
| `hotkey.keycode` | `9` (V) | macOS virtual keycode for the capture hotkey |

## 🏗️ How it's built

- **Backend:** FastAPI + SQLite, serving a small vanilla JS/HTML/CSS frontend
  — no build step, no frontend framework, no external CDN dependencies.
- **Capture:** a `rumps` (PyObjC) menu bar app listens for the global hotkey
  via a Quartz event tap, simulates `Cmd+C`, and reads the clipboard.
- **Lookups:** [dictionaryapi.dev](https://dictionaryapi.dev) for definitions,
  [MyMemory](https://mymemory.translated.net) for translations — both free
  and keyless. Lookups only happen for genuinely new words; re-adding a known
  word just bumps its review count.
- **Streak logic:** completing the daily sentence quiz is what keeps the
  streak alive; the word-adding goal is tracked separately as its own stat.
- **Games:** Wordle and Connections puzzle state lives in memory only (reset
  on server restart) since they're throwaway mini-games, not data worth
  persisting.

## 🤝 Contributing

Issues and PRs are welcome. This is a small, dependency-light personal tool —
please keep additions in that spirit rather than adding new frameworks or
external services.

## 📄 License

[MIT](LICENSE)

## 🙏 Credits

Built by [Ben](https://github.com/Ben41231). [Claude](https://claude.ai) was
used for proofreading during development. Definitions from
[dictionaryapi.dev](https://dictionaryapi.dev), translations from
[MyMemory](https://mymemory.translated.net).
