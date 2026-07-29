import sqlite3
import datetime
import random
import os

from server.config import DB_PATH, DATA_DIR, CONFIG

SCHEMA = """
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT NOT NULL,
    word_lower TEXT NOT NULL,
    definition TEXT,
    translation_de TEXT,
    part_of_speech TEXT,
    example_sentence TEXT,
    phonetic TEXT,
    date_added TEXT NOT NULL,
    times_reviewed INTEGER DEFAULT 0,
    mastered INTEGER DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_words_lower ON words(word_lower);

CREATE TABLE IF NOT EXISTS daily_activity (
    date TEXT PRIMARY KEY,
    words_added INTEGER DEFAULT 0,
    quiz_completed INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS quiz_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    word_id INTEGER NOT NULL,
    sentence TEXT NOT NULL,
    passed INTEGER NOT NULL,
    feedback TEXT,
    FOREIGN KEY(word_id) REFERENCES words(id)
);
"""


def get_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def today_str():
    return datetime.date.today().isoformat()


def _bump_daily_words(conn, date):
    conn.execute(
        """INSERT INTO daily_activity(date, words_added, quiz_completed)
           VALUES (?, 1, 0)
           ON CONFLICT(date) DO UPDATE SET words_added = words_added + 1""",
        (date,),
    )


def add_word(word, definition, translation_de, part_of_speech, example_sentence, phonetic):
    """Insert a new word, or if it already exists (case-insensitive), bump its
    review count instead of creating a duplicate / counting it toward today's goal."""
    conn = get_db()
    word_lower = word.strip().lower()
    existing = conn.execute("SELECT * FROM words WHERE word_lower = ?", (word_lower,)).fetchone()
    if existing:
        conn.execute("UPDATE words SET times_reviewed = times_reviewed + 1 WHERE id = ?", (existing["id"],))
        conn.commit()
        row = conn.execute("SELECT * FROM words WHERE id = ?", (existing["id"],)).fetchone()
        conn.close()
        return dict(row), False

    date = today_str()
    cur = conn.execute(
        """INSERT INTO words (word, word_lower, definition, translation_de, part_of_speech,
                               example_sentence, phonetic, date_added)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (word.strip(), word_lower, definition, translation_de, part_of_speech, example_sentence, phonetic, date),
    )
    _bump_daily_words(conn, date)
    conn.commit()
    row = conn.execute("SELECT * FROM words WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return dict(row), True


def list_words(search=None):
    conn = get_db()
    if search:
        rows = conn.execute(
            "SELECT * FROM words WHERE word LIKE ? OR definition LIKE ? OR translation_de LIKE ? ORDER BY date_added DESC, id DESC",
            (f"%{search}%", f"%{search}%", f"%{search}%"),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM words ORDER BY date_added DESC, id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_word(word_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def word_count():
    conn = get_db()
    n = conn.execute("SELECT COUNT(*) c FROM words").fetchone()["c"]
    conn.close()
    return n


def random_words(n=10):
    conn = get_db()
    rows = conn.execute("SELECT * FROM words ORDER BY times_reviewed ASC, RANDOM() LIMIT ?", (n * 3,)).fetchall()
    conn.close()
    pool = [dict(r) for r in rows]
    random.shuffle(pool)
    return pool[:n]


def record_quiz_submission(word_id, sentence, passed, feedback):
    conn = get_db()
    date = today_str()
    conn.execute(
        "INSERT INTO quiz_submissions (date, word_id, sentence, passed, feedback) VALUES (?, ?, ?, ?, ?)",
        (date, word_id, sentence, int(passed), feedback),
    )
    conn.execute("UPDATE words SET times_reviewed = times_reviewed + 1 WHERE id = ?", (word_id,))
    conn.commit()
    conn.close()


def mark_quiz_completed():
    conn = get_db()
    date = today_str()
    conn.execute(
        """INSERT INTO daily_activity(date, words_added, quiz_completed)
           VALUES (?, 0, 1)
           ON CONFLICT(date) DO UPDATE SET quiz_completed = 1""",
        (date,),
    )
    conn.commit()
    conn.close()


def get_daily_activity(date):
    conn = get_db()
    row = conn.execute("SELECT * FROM daily_activity WHERE date = ?", (date,)).fetchone()
    conn.close()
    return dict(row) if row else {"date": date, "words_added": 0, "quiz_completed": 0}


def get_activity_range(days=90):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM daily_activity WHERE date >= date('now', ?) ORDER BY date ASC",
        (f"-{days} days",),
    ).fetchall()
    conn.close()
    return {r["date"]: dict(r) for r in rows}


def get_streak():
    """Consecutive days (ending today or yesterday) where the daily sentence
    quiz was completed. A day is only 'broken' once a full day has passed
    without it -- adding words alone doesn't keep the streak alive."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM daily_activity ORDER BY date DESC").fetchall()
    conn.close()

    activity = {r["date"]: r for r in rows}
    streak = 0
    day = datetime.date.today()
    today_iso = day.isoformat()

    # If today hasn't met the goal yet, don't break the streak on today itself,
    # just don't count it yet either -- start checking from today backward,
    # but allow today to be "pending" (not yet a break).
    checking_today = True
    while True:
        iso = day.isoformat()
        rec = activity.get(iso)
        met = bool(rec and rec["quiz_completed"])
        if met:
            streak += 1
        elif iso == today_iso and checking_today:
            pass  # today still in progress, doesn't break the streak
        else:
            break
        day -= datetime.timedelta(days=1)
        checking_today = False
    return streak


def dashboard_stats():
    date = today_str()
    today = get_daily_activity(date)
    goal = CONFIG.get("daily_word_goal", 10)
    return {
        "words_today": today["words_added"],
        "goal": goal,
        "quiz_done_today": bool(today["quiz_completed"]),
        "streak": get_streak(),
        "total_words": word_count(),
        "activity": get_activity_range(90),
    }
