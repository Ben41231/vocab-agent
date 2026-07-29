import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.json")
EXAMPLE_PATH = os.path.join(ROOT, "config.example.json")
DATA_DIR = os.path.join(ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "vocab.db")


def load_config():
    path = CONFIG_PATH if os.path.exists(CONFIG_PATH) else EXAMPLE_PATH
    with open(path) as f:
        cfg = json.load(f)
    cfg["host"] = os.environ.get("VOCAB_HOST", cfg.get("host", "127.0.0.1"))
    cfg["port"] = int(os.environ.get("VOCAB_PORT", cfg.get("port", 8877)))
    return cfg


CONFIG = load_config()
