import datetime
import subprocess
import threading
import time
import webbrowser

import requests
import rumps
from AppKit import (
    NSEvent,
    NSEventModifierFlagCommand,
    NSEventModifierFlagControl,
    NSEventModifierFlagOption,
    NSPasteboard,
    NSPasteboardTypeString,
    NSSound,
)
from Quartz import (
    CGEventCreateKeyboardEvent,
    CGEventPost,
    CGEventSetFlags,
    kCGEventFlagMaskCommand,
    kCGHIDEventTap,
)

from server.config import CONFIG

BASE_URL = f"http://{CONFIG['host']}:{CONFIG['port']}"
HOTKEY_KEYCODE = CONFIG.get("hotkey", {}).get("keycode", 9)  # 9 = 'v'
REQUIRED_MODS = NSEventModifierFlagCommand | NSEventModifierFlagControl | NSEventModifierFlagOption
KEYCODE_C = 8


def _as_applescript_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def notify(title, message):
    # Escape into AppleScript string literals ourselves and pass as a single
    # argv element (no shell=True) -- safe even though the word/message text
    # is user/clipboard-derived.
    script = (
        f"display notification {_as_applescript_string(message)} "
        f"with title {_as_applescript_string(title)}"
    )
    subprocess.run(["osascript", "-e", script], check=False)


def play_sound(name="Pop"):
    try:
        NSSound.soundNamed_(name).play()
    except Exception:
        pass


def capture_selection_via_copy():
    """Simulate Cmd+C, then read the resulting clipboard text, restoring
    whatever was on the clipboard before. Returns None if nothing changed."""
    pasteboard = NSPasteboard.generalPasteboard()
    before_change_count = pasteboard.changeCount()
    before_text = pasteboard.stringForType_(NSPasteboardTypeString)

    down = CGEventCreateKeyboardEvent(None, KEYCODE_C, True)
    CGEventSetFlags(down, kCGEventFlagMaskCommand)
    up = CGEventCreateKeyboardEvent(None, KEYCODE_C, False)
    CGEventSetFlags(up, kCGEventFlagMaskCommand)
    CGEventPost(kCGHIDEventTap, down)
    CGEventPost(kCGHIDEventTap, up)

    time.sleep(0.2)

    after_text = None
    if pasteboard.changeCount() != before_change_count:
        after_text = pasteboard.stringForType_(NSPasteboardTypeString)
        if before_text is not None:
            pasteboard.clearContents()
            pasteboard.setString_forType_(before_text, NSPasteboardTypeString)

    return after_text


class VocabMenuBarApp(rumps.App):
    def __init__(self):
        super().__init__("Vocab", title="📚 …")
        self.paused = False
        self.last_reminder_date = None
        self.monitor = None

        self.pause_item = rumps.MenuItem("Pause Capture", callback=self.toggle_pause)
        self.menu = [
            rumps.MenuItem("Open Vocab List", callback=self.open_web),
            None,
            self.pause_item,
            None,
        ]

        self.start_global_monitor()
        self.refresh_timer = rumps.Timer(self.refresh_stats, 30)
        self.refresh_timer.start()
        self.reminder_timer = rumps.Timer(self.check_reminder, 60)
        self.reminder_timer.start()
        self.refresh_stats(None)

    # ---------------- Menu actions ----------------

    def open_web(self, _):
        webbrowser.open(BASE_URL)

    def toggle_pause(self, sender):
        self.paused = not self.paused
        sender.state = self.paused
        self.title = "⏸ Vocab" if self.paused else self._title_from_stats(self._last_stats)

    # ---------------- Stats / title ----------------

    def _title_from_stats(self, stats):
        if not stats:
            return "📚 …"
        return f"🔥{stats['streak']} · {stats['words_today']}/{stats['goal']}"

    _last_stats = None

    def refresh_stats(self, _):
        try:
            stats = requests.get(f"{BASE_URL}/api/stats", timeout=3).json()
            self._last_stats = stats
            if not self.paused:
                self.title = self._title_from_stats(stats)
        except requests.RequestException:
            self.title = "📚 offline"

    # ---------------- Daily reminder ----------------

    def check_reminder(self, _):
        try:
            reminder_time = CONFIG.get("reminder_time", "20:00")
            hh, mm = (int(x) for x in reminder_time.split(":"))
            now = datetime.datetime.now()
            today = now.date().isoformat()
            if self.last_reminder_date == today:
                return
            if now.hour != hh or now.minute < mm:
                return
            stats = requests.get(f"{BASE_URL}/api/stats", timeout=3).json()
            if stats.get("quiz_done_today"):
                self.last_reminder_date = today
                return
            sentence_goal = CONFIG.get("daily_sentence_goal", 5)
            notify("✍️ Vocab quiz", f"Write your {sentence_goal} sentences for today! 🔥 Keep your streak alive.")
            self.last_reminder_date = today
        except requests.RequestException:
            pass

    # ---------------- Global hotkey ----------------

    def start_global_monitor(self):
        def handler(event):
            if self.paused:
                return
            flags = event.modifierFlags() & (
                NSEventModifierFlagCommand | NSEventModifierFlagControl | NSEventModifierFlagOption
            )
            if flags == REQUIRED_MODS and event.keyCode() == HOTKEY_KEYCODE:
                threading.Thread(target=self.on_hotkey, daemon=True).start()

        # NSEventMaskKeyDown == 1 << 10
        self.monitor = NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(1 << 10, handler)

    def on_hotkey(self):
        text = capture_selection_via_copy()
        if not text:
            notify("⚠️ Vocab", "No selection found — highlight a word first.")
            return
        word = text.strip()
        if not word or len(word) > 60 or "\n" in word:
            notify("⚠️ Vocab", "That doesn't look like a single word/phrase.")
            return
        try:
            resp = requests.post(f"{BASE_URL}/api/words", json={"word": word}, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException:
            notify("🔌 Vocab", "Couldn't reach the vocab server. Is it running?")
            return

        stats = data["stats"]
        self._last_stats = stats
        if not self.paused:
            self.title = self._title_from_stats(stats)

        if data["is_new"]:
            play_sound()
            w = data["word"]
            notify(f"📚 Added “{w['word']}”", f"{w['translation_de']} · {stats['words_today']}/{stats['goal']} today · 🔥{stats['streak']}")
        else:
            notify(f"🔁 Already know “{word}”", "Reviewed again — nice reinforcement.")


def main():
    VocabMenuBarApp().run()


if __name__ == "__main__":
    main()
