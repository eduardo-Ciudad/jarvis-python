import sys
import time
import asyncio
import threading
import json
import websockets
from rich.console import Console
from src.audio.listener import record
from src.ai.transcriber import transcribe
from src.ai.brain import respond
from src.audio.speaker import speak

sys.stdout.reconfigure(encoding="utf-8")

console = Console()
_EXIT_WORDS = {"sair", "encerrar"}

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


# ── Main loop ─────────────────────────────────────────────────────────────────

def _should_exit(text: str) -> bool:
    return any(word in text.lower() for word in _EXIT_WORDS)


def main() -> None:
    t = threading.Thread(target=_ws_thread, daemon=True)
    t.start()
    console.print(
        "[bold cyan]Jarvis iniciado. WebSocket em ws://127.0.0.1:8765[/bold cyan]\n"
    )
    broadcast({"event": "idle"})

    try:
        while True:
            console.print("[bold green]Ouvindo...[/bold green]")
            broadcast({"event": "ouvindo"})
            wav_path = record()

            console.print("[bold yellow]Transcrevendo...[/bold yellow]")
            broadcast({"event": "transcrevendo"})
            text = transcribe(wav_path)

            if not text:
                broadcast({"event": "idle"})
                continue

            console.print(f"[white]Você:[/white] {text}")
            broadcast({"event": "usuario", "texto": text})

            if _should_exit(text):
                broadcast({"event": "pensando"})
                farewell = respond("O usuário quer encerrar. Despeça-se brevemente.")
                console.print(f"[white]Jarvis:[/white] {farewell}")
                broadcast({"event": "falando", "texto": farewell})
                speak(farewell)
                broadcast({"event": "idle"})
                break

            console.print("[bold blue]Pensando...[/bold blue]")
            broadcast({"event": "pensando"})
            reply = respond(text)

            console.print(f"[white]Jarvis:[/white] {reply}")
            broadcast({"event": "falando", "texto": reply})
            speak(reply)
            time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n[bold red]Encerrando. Até logo.[/bold red]")
        broadcast({"event": "idle"})


if __name__ == "__main__":
    main()
