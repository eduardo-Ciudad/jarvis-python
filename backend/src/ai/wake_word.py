import os
import tempfile
import wave
import pyaudio
from src.ai._whisper_model import model as _model

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024
RECORD_SECONDS = 2


def listen_for_wake_word() -> bool:
    """Grava 2 segundos e retorna True se 'jarvis' for detectado."""
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK,
    )

    frames = []
    for _ in range(int(RATE / CHUNK * RECORD_SECONDS)):
        frames.append(stream.read(CHUNK, exception_on_overflow=False))

    stream.stop_stream()
    stream.close()
    sample_size = audio.get_sample_size(FORMAT)
    audio.terminate()

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(sample_size)
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))

    try:
        segments, _ = _model.transcribe(tmp.name, language="pt")
        text = " ".join(seg.text for seg in segments).strip().lower()
        return "jarvis" in text
    except Exception:
        return False
    finally:
        try:
            os.remove(tmp.name)
        except OSError:
            pass
