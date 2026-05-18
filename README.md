# Jarvis — Assistente Pessoal de Voz

Assistente pessoal de voz rodando localmente, com personalidade do Jarvis do Iron Man.

## Como funciona

1. Ouve pelo microfone por 5 segundos
2. Transcreve com Whisper local (sem custo, sem API key)
3. Processa com Claude (Anthropic) mantendo contexto da conversa
4. Responde em voz alta com ElevenLabs

## Pré-requisitos

- Python 3.11+
- Conta Anthropic com API key → https://console.anthropic.com
- Conta ElevenLabs com API key e Voice ID → https://elevenlabs.io

## Configuração

```bash
cp .env.example .env
```

Preencha o `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
ELEVENLABS_API_KEY=sk_...
ELEVENLABS_VOICE_ID=<id da voz escolhida>
```

## Instalação

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

> **Nota:** PyAudio no Windows pode exigir instalação manual.
> Baixe o wheel correto em https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
> e instale com `pip install PyAudio‑0.2.14‑cpXX‑cpXX‑win_amd64.whl`

## Execução

```bash
python main.py
```

Na primeira execução o Whisper baixa o modelo `base` (~140 MB).

## Comandos de voz

- **"sair"** ou **"encerrar"** — Jarvis se despede e o programa termina
- **Ctrl+C** — encerramento imediato

## Estrutura

```
jarvis/
├── main.py
├── .env
├── requirements.txt
└── src/
    ├── config.py
    ├── audio/
    │   ├── listener.py    # captura microfone
    │   └── speaker.py     # TTS ElevenLabs
    └── ai/
        ├── transcriber.py # STT Whisper local
        └── brain.py       # Claude + histórico
```
