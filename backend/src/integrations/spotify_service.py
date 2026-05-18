import spotipy
from spotipy.oauth2 import SpotifyOAuth
from config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REDIRECT_URI


class SpotifyService:
    def __init__(self) -> None:
        if not SPOTIFY_CLIENT_ID:
            raise RuntimeError("SPOTIFY_CLIENT_ID não configurado no .env")
        self._sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=SPOTIFY_CLIENT_ID,
                client_secret=SPOTIFY_CLIENT_SECRET,
                redirect_uri=SPOTIFY_REDIRECT_URI,
                scope="user-modify-playback-state user-read-playback-state",
            )
        )

    def tocar(self, query: str) -> None:
        results = self._sp.search(q=query, limit=1, type="track")
        items = results.get("tracks", {}).get("items", [])
        if items:
            self._sp.start_playback(uris=[items[0]["uri"]])

    def pausar(self) -> None:
        self._sp.pause_playback()

    def continuar(self) -> None:
        self._sp.start_playback()

    def proxima(self) -> None:
        self._sp.next_track()

    def anterior(self) -> None:
        self._sp.previous_track()

    def volume(self, nivel: int) -> None:
        self._sp.volume(max(0, min(100, nivel)))
