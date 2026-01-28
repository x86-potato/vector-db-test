import tomllib  # Python 3.11+
from pathlib import Path
import os

def load_config():
    with open('pyproject.toml', 'rb') as f:
        data = tomllib.load(f)
    return data['tool']['myproject']

config = load_config()

LLM_API_URL = config.get("LLM_API_URL")
VIDEO_IDS = config.get("VIDEO_IDS", [])
PATH_TO_LOCAL_EMBEDDING_MODEL = config.get("PATH_TO_LOCAL_EMBEDDING_MODEL")
API_KEY = os.environ["YOUTUBE_API_KEY"]