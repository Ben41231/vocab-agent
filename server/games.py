import random
import re
import uuid

from server import db

# In-memory puzzle state. These are throwaway mini-games, not data worth
# persisting -- a server restart just means a fresh puzzle, which is fine.
_wordle_puzzles = {}
_connections_puzzles = {}


def flashcards(limit=40):
    words = db.list_words()
    random.shuffle(words)
    return words[:limit]


# ---------------- Wordle ----------------

def wordle_new():
    words = [w for w in db.list_words() if re.fullmatch(r"[A-Za-z]{4,8}", w["word"])]
    if not words:
        return None
    target = random.choice(words)
    puzzle_id = str(uuid.uuid4())
    _wordle_puzzles[puzzle_id] = {"word_id": target["id"], "word": target["word"].lower(), "guesses": 0}
    return {"puzzle_id": puzzle_id, "length": len(target["word"])}


def wordle_guess(puzzle_id, guess):
    puzzle = _wordle_puzzles.get(puzzle_id)
    if not puzzle:
        return {"error": "Puzzle not found or expired. Start a new one."}

    answer = puzzle["word"]
    guess = (guess or "").strip().lower()
    if len(guess) != len(answer):
        return {"error": f"Guess must be {len(answer)} letters."}

    puzzle["guesses"] += 1
    feedback = ["absent"] * len(answer)
    answer_chars = list(answer)

    # First pass: correct positions
    for i, ch in enumerate(guess):
        if ch == answer_chars[i]:
            feedback[i] = "correct"
            answer_chars[i] = None

    # Second pass: right letter, wrong position
    for i, ch in enumerate(guess):
        if feedback[i] == "correct":
            continue
        if ch in answer_chars:
            feedback[i] = "present"
            answer_chars[answer_chars.index(ch)] = None

    won = guess == answer
    result = {"feedback": feedback, "won": won, "guesses": puzzle["guesses"]}

    if won or puzzle["guesses"] >= 6:
        word_record = db.get_word(puzzle["word_id"])
        result["reveal"] = word_record
        del _wordle_puzzles[puzzle_id]

    return result


# ---------------- Connections ----------------

CATEGORY_LABELS = {
    "noun": "Nouns",
    "verb": "Verbs",
    "adjective": "Adjectives",
    "adverb": "Adverbs",
}


def _group_by_pos(words):
    buckets = {}
    for w in words:
        buckets.setdefault(w["part_of_speech"], []).append(w)
    groups = []
    for pos, items in buckets.items():
        if len(items) >= 4 and pos in CATEGORY_LABELS:
            random.shuffle(items)
            groups.append((CATEGORY_LABELS[pos], items[:4]))
    return groups


def _group_by_length(words):
    sorted_words = sorted(words, key=lambda w: len(w["word"]))
    n = len(sorted_words)
    quartile = n // 4
    if quartile < 1:
        return []
    labels = ["Shortest words", "Short-ish words", "Long-ish words", "Longest words"]
    groups = []
    for i in range(4):
        chunk = sorted_words[i * quartile: (i + 1) * quartile][:4]
        if len(chunk) == 4:
            groups.append((labels[i], chunk))
    return groups


def connections_new():
    words = db.list_words()
    if len(words) < 16:
        return None

    groups = _group_by_pos(words)
    if len(groups) < 4:
        groups = _group_by_length(words)
    if len(groups) < 4:
        return None
    groups = groups[:4]

    tiles = []
    for label, items in groups:
        for w in items:
            tiles.append({"id": w["id"], "word": w["word"]})
    random.shuffle(tiles)

    puzzle_id = str(uuid.uuid4())
    _connections_puzzles[puzzle_id] = {
        "groups": {label: [w["id"] for w in items] for label, items in groups},
        "solved": [],
    }
    return {"puzzle_id": puzzle_id, "tiles": tiles}


def connections_guess(puzzle_id, word_ids):
    puzzle = _connections_puzzles.get(puzzle_id)
    if not puzzle:
        return {"error": "Puzzle not found or expired. Start a new one."}

    word_ids = set(word_ids)
    for label, ids in puzzle["groups"].items():
        if label in puzzle["solved"]:
            continue
        if set(ids) == word_ids:
            puzzle["solved"].append(label)
            done = len(puzzle["solved"]) == len(puzzle["groups"])
            if done:
                del _connections_puzzles[puzzle_id]
            return {"correct": True, "label": label, "done": done}

    return {"correct": False}
