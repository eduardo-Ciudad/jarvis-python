import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Variável obrigatória '{key}' não encontrada no .env"
        )
    return value

ANTHROPIC_API_KEY: str = _require("ANTHROPIC_API_KEY")
ELEVENLABS_API_KEY: str = _require("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID: str = _require("ELEVENLABS_VOICE_ID")
