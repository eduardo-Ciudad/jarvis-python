from faster_whisper import WhisperModel

# Instância compartilhada — carregada uma única vez por todo o processo
model = WhisperModel("base", device="cpu", compute_type="int8")
