import io
import os
import wave
import threading
import urllib.request
from flask import Flask, request, Response, jsonify

app = Flask(__name__)

VOICE_DIR = os.environ.get("PIPER_VOICE_DIR", "/app/voices")
DEFAULT_VOICE = os.environ.get("PIPER_DEFAULT_VOICE", "fr_FR-siwis-medium")
API_KEY = os.environ.get("PIPER_API_KEY", "").strip()
os.makedirs(VOICE_DIR, exist_ok=True)

# Mapping des 10 modeles supportes par Alex IA v3.1.1 (Hugging Face rhasspy/piper-voices)
VOICE_URLS = {
    "fr_FR-siwis-medium": "fr/fr_FR/siwis/medium/fr_FR-siwis-medium",
    "fr_FR-siwis-low": "fr/fr_FR/siwis/low/fr_FR-siwis-low",
    "fr_FR-upmc-medium": "fr/fr_FR/upmc/medium/fr_FR-upmc-medium",
    "fr_FR-tom-medium": "fr/fr_FR/tom/medium/fr_FR-tom-medium",
    "fr_FR-gilles-low": "fr/fr_FR/gilles/low/fr_FR-gilles-low",
    "fr_FR-mls-medium": "fr/fr_FR/mls/medium/fr_FR-mls-medium",
    "fr_FR-mls_1840-low": "fr/fr_FR/mls_1840/low/fr_FR-mls_1840-low",
    "en_US-lessac-medium": "en/en_US/lessac/medium/en_US-lessac-medium",
    "en_US-ryan-medium": "en/en_US/ryan/medium/en_US-ryan-medium",
    "es_ES-davefx-medium": "es/es_ES/davefx/medium/es_ES-davefx-medium",
}
HF_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

_loaded_voices = {}
_lock = threading.Lock()


def ensure_voice_files(voice_name: str):
    if voice_name not in VOICE_URLS:
        voice_name = DEFAULT_VOICE
    rel = VOICE_URLS[voice_name]
    onnx_path = os.path.join(VOICE_DIR, f"{voice_name}.onnx")
    json_path = os.path.join(VOICE_DIR, f"{voice_name}.onnx.json")

    for ext, dest in ((".onnx", onnx_path), (".onnx.json", json_path)):
        if not os.path.exists(dest) or os.path.getsize(dest) < 100:
            url = f"{HF_BASE}/{rel}{ext}"
            tmp = dest + ".part"
            req = urllib.request.Request(url, headers={"User-Agent": "AlexIA-Piper-Server/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                while True:
                    chunk = r.read(1024 * 256)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(tmp, dest)
    return onnx_path, json_path


def get_voice(voice_name: str):
    if voice_name not in VOICE_URLS:
        voice_name = DEFAULT_VOICE
    with _lock:
        if voice_name in _loaded_voices:
            return _loaded_voices[voice_name], voice_name
        from piper.voice import PiperVoice
        onnx_path, json_path = ensure_voice_files(voice_name)
        v = PiperVoice.load(onnx_path, config_path=json_path)
        _loaded_voices[voice_name] = v
        return v, voice_name


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "Alex IA Piper TTS", "defaultVoice": DEFAULT_VOICE, "voices": list(VOICE_URLS.keys())})


@app.get("/voices")
def list_voices():
    return jsonify({k: {"name": k, "lang": k[:5].replace("_", "-")} for k in VOICE_URLS})


@app.post("/")
@app.post("/synthesize")
def synthesize():
    if API_KEY:
        auth = request.headers.get("Authorization", "")
        if auth != f"Bearer {API_KEY}":
            return jsonify({"ok": False, "error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify({"ok": False, "error": "Texte vide"}), 400
    if len(text) > 1900:
        text = text[:1900]

    req_voice = str(data.get("voice", DEFAULT_VOICE)).strip()
    try:
        length_scale = float(data.get("length_scale", 1.0))
    except (TypeError, ValueError):
        length_scale = 1.0
    length_scale = max(0.5, min(2.0, length_scale))

    try:
        voice, used_voice = get_voice(req_voice)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav_file:
            voice.synthesize(text, wav_file, length_scale=length_scale)
        audio = buf.getvalue()
        return Response(
            audio,
            status=200,
            mimetype="audio/wav",
            headers={
                "X-TTS-Provider": "piper-tts",
                "X-TTS-Voice": used_voice,
                "Cache-Control": "no-store",
            },
        )
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "7860"))
    app.run(host="0.0.0.0", port=port)
