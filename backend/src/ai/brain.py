import anthropic
from config import ANTHROPIC_API_KEY

_SYSTEM = (
    "Você é Jarvis, assistente pessoal de Eduardo. Seja direto, inteligente e levemente "
    "sarcástico como o Jarvis do filme Iron Man. Respostas curtas e precisas. Nunca "
    "se comporte como IA genérica. Fale português brasileiro natural."
)

_MODEL = "claude-sonnet-4-6"
_MAX_TOKENS = 300

_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
_history: list[dict] = []


def respond(text: str) -> str:
    _history.append({"role": "user", "content": text})
    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=_MAX_TOKENS,
            system=_SYSTEM,
            messages=_history,
        )
        reply = response.content[0].text
        _history.append({"role": "assistant", "content": reply})
        return reply
    except Exception as exc:
        print(f"[brain] Erro ao consultar Claude: {exc}")
        _history.pop()
        return "Desculpe, não consegui processar isso agora."
