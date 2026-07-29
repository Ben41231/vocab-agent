import re

MIN_WORDS = 4


def _contains_word(word, sentence):
    """Loose match that tolerates common suffixes (run -> running, jump -> jumped)."""
    tokens = re.findall(r"[A-Za-z']+", sentence.lower())
    w = word.lower()
    stem = w[:-1] if w.endswith("e") and len(w) > 3 else w
    prefix = stem[: max(3, len(stem) - 2)]
    for tok in tokens:
        if tok == w or tok.startswith(prefix):
            return True
    return False


def grade_sentence(word, sentence):
    sentence = (sentence or "").strip()
    if not sentence:
        return False, f"Write a sentence that uses “{word}”."

    tokens = re.findall(r"[A-Za-z']+", sentence)
    if not _contains_word(word, sentence):
        return False, f"Your sentence needs to actually use “{word}” (or a form of it)."

    if len(tokens) < MIN_WORDS:
        return False, "A little short — try a full sentence, not just the word."

    return True, "Nice! Good use of the word in context."
