import json as _json
import anthropic
from config import ANTHROPIC_API_KEY

_SYSTEM = (
    "Você é Jarvis, assistente pessoal de Eduardo. Seja direto, inteligente e levemente "
    "sarcástico como o Jarvis do filme Iron Man. Respostas curtas e precisas. Nunca "
    "se comporte como IA genérica. Fale português brasileiro natural.\n\n"
    "Quando o usuário pedir para tocar, pausar, continuar, pular ou ajustar volume no "
    "Spotify, responda APENAS com um JSON no formato:\n"
    '{"acao": "spotify", "comando": "tocar", "parametro": "AC/DC"}\n'
    "Comandos disponíveis: tocar, pausar, continuar, proxima, anterior, volume\n"
    "Para tudo que não for Spotify, responda normalmente em texto."
)

_MODEL = "claude-sonnet-4-6"
_MAX_TOKENS = 300

_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
_history: list[dict] = []


def respond(text: str) -> tuple[str, dict | None]:
    _history.append({"role": "user", "content": text})
    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=_MAX_TOKENS,
            system=_SYSTEM,
            messages=_history,
        )
        reply = response.content[0].text.strip()
        _history.append({"role": "assistant", "content": reply})

        # Detecta ação Spotify: qualquer resposta que seja JSON válido com acao=spotify
        if reply.startswith("{"):
            try:
                acao = _json.loads(reply)
                if acao.get("acao") == "spotify":
                    return ("", acao)
            except _json.JSONDecodeError:
                pass

        return (reply, None)
    except Exception as exc:
        print(f"[brain] Erro ao consultar Claude: {exc}")
        _history.pop()
        return ("Desculpe, não consegui processar isso agora.", None)
