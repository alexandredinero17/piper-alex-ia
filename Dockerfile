FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PORT=7860 \
    PIPER_VOICE_DIR=/app/voices \
    PIPER_DEFAULT_VOICE=fr_FR-siwis-medium

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Pre-telecharge la voix francaise par defaut pour une reponse instantanee des le 1er appel
RUN python3 -c "import app; app.ensure_voice_files('fr_FR-siwis-medium')" || true

EXPOSE 7860
CMD ["sh", "-c", "gunicorn -w 1 --threads 2 --timeout 120 -b 0.0.0.0:${PORT:-7860} app:app"]
