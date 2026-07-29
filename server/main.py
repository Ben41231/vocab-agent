import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from server import db, games
from server.config import CONFIG
from server.lookup import get_word_info
from server.quiz import grade_sentence

db.init_db()

app = FastAPI()

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")


class AddWordRequest(BaseModel):
    word: str


class QuizSubmitRequest(BaseModel):
    word_id: int
    sentence: str


class WordleGuessRequest(BaseModel):
    puzzle_id: str
    guess: str


class ConnectionsGuessRequest(BaseModel):
    puzzle_id: str
    word_ids: List[int]


@app.get("/api/stats")
def stats():
    return db.dashboard_stats()


@app.post("/api/words")
def add_word(req: AddWordRequest):
    word = req.word.strip()
    if not word or len(word) > 60 or not word.replace(" ", "").replace("-", "").isalpha():
        raise HTTPException(400, "That doesn't look like a single word or short phrase.")

    info = get_word_info(word)
    record, is_new = db.add_word(
        word,
        info["definition"],
        info["translation_de"],
        info["part_of_speech"],
        info["example_sentence"],
        info["phonetic"],
    )
    return {"word": record, "is_new": is_new, "stats": db.dashboard_stats()}


@app.get("/api/words")
def words(search: Optional[str] = None):
    return db.list_words(search)


@app.get("/api/quiz")
def quiz():
    goal = CONFIG.get("daily_sentence_goal", 5)
    picked = db.random_words(goal)
    if not picked:
        raise HTTPException(400, "Add some words first before taking the quiz.")
    return {"words": picked}


@app.post("/api/quiz/submit")
def quiz_submit(req: QuizSubmitRequest):
    word = db.get_word(req.word_id)
    if not word:
        raise HTTPException(404, "Word not found.")
    passed, feedback = grade_sentence(word["word"], req.sentence)
    db.record_quiz_submission(req.word_id, req.sentence, passed, feedback)
    return {"passed": passed, "feedback": feedback}


@app.post("/api/quiz/complete")
def quiz_complete():
    db.mark_quiz_completed()
    return db.dashboard_stats()


@app.get("/api/games/flashcards")
def flashcards():
    return games.flashcards()


@app.get("/api/games/wordle/new")
def wordle_new():
    puzzle = games.wordle_new()
    if not puzzle:
        raise HTTPException(400, "No 4-8 letter words in your list yet.")
    return puzzle


@app.post("/api/games/wordle/guess")
def wordle_guess(req: WordleGuessRequest):
    return games.wordle_guess(req.puzzle_id, req.guess)


@app.get("/api/games/connections/new")
def connections_new():
    puzzle = games.connections_new()
    if not puzzle:
        raise HTTPException(400, "You need at least 16 words in your list to play Connections.")
    return puzzle


@app.post("/api/games/connections/guess")
def connections_guess(req: ConnectionsGuessRequest):
    return games.connections_guess(req.puzzle_id, req.word_ids)


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
