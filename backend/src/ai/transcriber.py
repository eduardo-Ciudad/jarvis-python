import os
from src.ai._whisper_model import model as _model


def transcribe(wav_path: str) -> str:
    try:
        segments, _ = _model.transcribe(wav_path, language="pt")
        return " ".join(seg.text for seg in segments).strip()
    except Exception as exc:
        print(f"[transcriber] Erro ao transcrever: {exc}")
        return ""
    finally:
        try:
            os.remove(wav_path)
        except OSError:
            pass
