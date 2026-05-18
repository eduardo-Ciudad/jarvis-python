import sys
import time
import asyncio
import threading
import json
import websockets
from rich.console import Console
from src.audio.listener import record
from src.ai.transcriber import transcribe
from src.ai.wake_word import listen_for_wake_word
from src.ai.brain import respond
from src.audio.speaker import speak

sys.stdout.reconfigure(encoding="utf-8")

console = Console()
_EXIT_WORDS = {"sair", "encerrar"}
_ACTIVE_TIMEOUT = 30  # segundos sem fala antes de voltar ao standby

# ── WebSocket server ──────────────────────────────────────────────────────────

_clients = set()
_ws_loop = asyncio.new_event_loop()


async def _ws_handler(websocket):
    _clients.add(websocket)
    try:
        await websocket.wait_closed()
    finally:
        _clients.discard(websocket)


async def _broadcast_async(data):
    if _clients:
        mensagem = json.dumps(data)
        await asyncio.gather(
            *[c.send(mensagem) for c in _clients.copy()],
            return_exceptions=True,
        )


def broadcast(data):
    if _ws_loop.is_running():
        asyncio.run_coroutine_threadsafe(_broadcast_async(data), _ws_loop)


async def _run_ws_server():
    async with websockets.serve(_ws_handler, "127.0.0.1", 8765):
        await asyncio.Future()


def _ws_thread():
    asyncio.set_event_loop(_ws_loop)
    _ws_loop.run_until_complete(_run_ws_server())


# ── Spotify (opcional) ────────────────────────────────────────────────────────

try:
    from src.integrations.spotify_service import SpotifyService
    _spotify = SpotifyService()
    _spotify_available = True
except Exception as exc:
    console.print(f"[yellow][spotify] Não disponível: {exc}[/yellow]")
    _spotify = None
    _spotify_available = False


def _executar_spotify(acao: dict) -> None:
    if not _spotify_available:
        return
    cmd = acao.get("comando", "")
    param = acao.get("parametro", "")
    try:
        match cmd:
            case "tocar":     _spotify.tocar(param)
            case "pausar":    _spotify.pausar()
            case "continuar": _spotify.continuar()
            case "proxima":   _spotify.proxima()
            case "anterior":  _spotify.anterior()
            case "volume":    _spotify.volume(int(param))
    except Exception as exc:
        print(f"[spotify] Erro ao executar '{cmd}': {exc}")


def _confirmacao_spotify(acao: dict) -> str:
    cmd   = acao.get("comando", "")
    param = acao.get("parametro", "")
    return {
        "tocar":    f"Tocando {param}, senhor.",
        "pausar":   "Música pausada, senhor.",
        "continuar":"Continuando, senhor.",
        "proxima":  "Próxima música, senhor.",
        "anterior": "Música anterior, senhor.",
        "volume":   f"Volume ajustado para {param}%, senhor.",
    }.get(cmd, "Feito, senhor.")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _should_exit(text: str) -> bool:
    return any(word in text.lower() for word in _EXIT_WORDS)


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    t = threading.Thread(target=_ws_thread, daemon=True)
    t.start()
    console.print(
        "[bold cyan]Jarvis iniciado. WebSocket em ws://127.0.0.1:8765[/bold cyan]\n"
    )

    try:
        while True:
            # ── STANDBY: aguarda wake word ─────────────────────────────────────
            console.print("[dim]Em espera — diga 'Ei Jarvis'...[/dim]")
            broadcast({"event": "standby"})

            while not listen_for_wake_word():
                broadcast({"event": "standby"})

            # Wake word detectada
            broadcast({"event": "ativado"})
            console.print("[bold cyan]Wake word detectada![/bold cyan]")
            speak("Sim, Eduardo?")

            # ── ACTIVE: escuta, transcreve e responde ──────────────────────────
            deadline = time.time() + _ACTIVE_TIMEOUT
            responded = False

            while time.time() < deadline and not responded:
                console.print("[bold green]Ouvindo...[/bold green]")
                broadcast({"event": "ouvindo"})
                wav_path = record()

                console.print("[bold yellow]Transcrevendo...[/bold yellow]")
                broadcast({"event": "transcrevendo"})
                text = transcribe(wav_path)

                if not text:
                    continue

                console.print(f"[white]Você:[/white] {text}")
                broadcast({"event": "usuario", "texto": text})

                if _should_exit(text):
                    broadcast({"event": "pensando"})
                    farewell, _ = respond(
                        "O usuário quer encerrar. Despeça-se brevemente."
                    )
                    console.print(f"[white]Jarvis:[/white] {farewell}")
                    broadcast({"event": "falando", "texto": farewell})
                    speak(farewell)
                    broadcast({"event": "idle"})
                    return

                console.print("[bold blue]Pensando...[/bold blue]")
                broadcast({"event": "pensando"})
                texto, acao = respond(text)

                if acao:
                    _executar_spotify(acao)
                    confirmacao = _confirmacao_spotify(acao)
                    console.print(f"[white]Jarvis:[/white] {confirmacao}")
                    broadcast({"event": "falando", "texto": confirmacao})
                    speak(confirmacao)
                else:
                    console.print(f"[white]Jarvis:[/white] {texto}")
                    broadcast({"event": "falando", "texto": texto})
                    speak(texto)

                time.sleep(1)
                responded = True  # Após responder, volta ao standby

            if not responded:
                console.print("[dim]Timeout — voltando ao standby[/dim]")

    except KeyboardInterrupt:
        console.print("\n[bold red]Encerrando. Até logo.[/bold red]")
        broadcast({"event": "idle"})


if __name__ == "__main__":
    main()
