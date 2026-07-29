import requests

from server.config import CONFIG

DICTIONARY_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{}"
TRANSLATE_URL = "https://api.mymemory.translated.net/get"

TIMEOUT = 6


def fetch_definition(word):
    """Returns (definition, part_of_speech, example_sentence, phonetic) or Nones if not found."""
    try:
        resp = requests.get(DICTIONARY_URL.format(word.strip().lower()), timeout=TIMEOUT)
        if resp.status_code != 200:
            return None, None, None, None
        data = resp.json()
        entry = data[0]
        phonetic = entry.get("phonetic") or next(
            (p.get("text") for p in entry.get("phonetics", []) if p.get("text")), None
        )
        meaning = entry["meanings"][0]
        part_of_speech = meaning.get("partOfSpeech")
        definition_obj = meaning["definitions"][0]
        definition = definition_obj.get("definition")
        example = definition_obj.get("example")
        if not example:
            for m in entry.get("meanings", []):
                for d in m.get("definitions", []):
                    if d.get("example"):
                        example = d["example"]
                        break
                if example:
                    break
        return definition, part_of_speech, example, phonetic
    except (requests.RequestException, KeyError, IndexError, ValueError):
        return None, None, None, None


def fetch_translation(word, target_lang="de"):
    try:
        params = {"q": word.strip(), "langpair": f"en|{target_lang}"}
        email = CONFIG.get("mymemory_email")
        if email:
            params["de"] = email
        resp = requests.get(TRANSLATE_URL, params=params, timeout=TIMEOUT)
        if resp.status_code != 200:
            return None
        data = resp.json()
        translated = data.get("responseData", {}).get("translatedText")
        # MyMemory echoes the input back untranslated if it can't translate;
        # treat that as "no translation found".
        if translated and translated.strip().lower() != word.strip().lower():
            return translated
        return None
    except (requests.RequestException, ValueError):
        return None


def get_word_info(word):
    definition, part_of_speech, example, phonetic = fetch_definition(word)
    translation = fetch_translation(word)
    return {
        "definition": definition or "No definition found.",
        "part_of_speech": part_of_speech or "unknown",
        "example_sentence": example,
        "phonetic": phonetic,
        "translation_de": translation or "?",
    }
