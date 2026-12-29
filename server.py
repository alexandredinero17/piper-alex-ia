import os
import subprocess
import tempfile
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="Alex IA - Piper TTS")

MODEL_PATH = os.environ.get("PIPER_MODEL", "/app/voices/fr_FR-siwis-medium.onnx")
CONFIG_PATH = MODEL_PATH + ".json"


class TtsRequest(BaseModel):
    text: str
    language: str | None = "fr"
    voice: str | None = "fr_FR-siwis-medium"
    speed: float | None = 1.0
    rate: float | None = 1.0


@app.get("/health")
def health():
    return {"status": "ok", "engine": "piper", "model_ready": os.path.exists(MODEL_PATH)}


@app.get("/voices")
def voices():
    return {"ok": True, "voices": ["fr_FR-siwis-medium"]}


@app.post("/tts")
def tts(req: TtsRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Texte manquant.")
    if not os.path.exists(MODEL_PATH):
        raise HTTPException(status_code=503, detail="Modèle Piper introuvable.")

    speed = req.speed if req.speed is not None else (req.rate if req.rate is not None else 1.0)
    speed = max(0.6, min(1.6, float(speed)))
    length_scale = round(1.0 / speed, 3)

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        out_path = tmp.name

    try:
        proc = subprocess.run(
            [
                "piper",
                "--model", MODEL_PATH,
                "--config", CONFIG_PATH,
                "--length_scale", str(length_scale),
                "--output_file", out_path,
            ],
            input=text[:1800].encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=25,
        )
        if proc.returncode != 0 or not os.path.exists(out_path):
            return JSONResponse(
                {"ok": False, "error": proc.stderr.decode("utf-8", errors="ignore")[:300]},
                status_code=500,
            )
        return FileResponse(out_path, media_type="audio/wav", filename="speech.wav")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Délai TTS dépassé.")
