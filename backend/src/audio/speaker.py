import io
import pygame
from elevenlabs import ElevenLabs
from config import ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID

_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
pygame.mixer.init()


def speak(text: str) -> None:
    try:
        audio_stream = _client.text_to_speech.convert(
            voice_id=ELEVENLABS_VOICE_ID,
            text=text,
            model_id="eleven_multilingual_v2",
            output_format="mp3_44100_128",
        )
        audio_bytes = b"".join(audio_stream)
        pygame.mixer.music.load(io.BytesIO(audio_bytes), "mp3")
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
    except Exception as exc:
        print(f"[speaker] Erro ao reproduzir áudio: {exc}")
