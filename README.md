# Alex IA — Serveur Piper TTS

Serveur HTTP **Piper TTS** prêt à être poussé sur **GitHub** puis déployé gratuitement via Docker sur **Hugging Face Spaces**, **Render** ou **Railway**.

> **Important :** GitHub Pages ne peut pas exécuter Python/Piper directement (uniquement des fichiers statiques). Il faut pousser ce dépôt sur GitHub, puis le connecter à un hébergeur Docker gratuit pour obtenir une vraie URL `https://...`.

## Modèles inclus (téléchargés automatiquement à la demande)
- `fr_FR-siwis-medium` *(pré-téléchargé au build — défaut)*
- `fr_FR-siwis-low`, `fr_FR-upmc-medium`, `fr_FR-tom-medium`, `fr_FR-gilles-low`, `fr_FR-mls-medium`, `fr_FR-mls_1840-low`
- `en_US-lessac-medium`, `en_US-ryan-medium`
- `es_ES-davefx-medium`

## Déploiement rapide (Option gratuite recommandée : Hugging Face Spaces)
1. Crée un **Space** sur [huggingface.co/spaces](https://huggingface.co/spaces) → choisis **Docker** (SDK : Blank).
2. Envoie les fichiers de ce dossier (`Dockerfile`, `app.py`, `requirements.txt`).
3. Une fois le statut **Running**, récupère l'URL publique du Space (ex. `https://ton-nom-alexia-piper.hf.space/`).
4. Dans **Cloudflare Workers** (`mon-ia`), ajoute la variable/secret :
   - **`PIPER_TTS_URL`** = `https://ton-nom-alexia-piper.hf.space/`
   - **`PIPER_TTS_VOICE_FR`** = `fr_FR-siwis-medium` *(optionnel)*
   - **`PIPER_TTS_API_KEY`** = *(optionnel — seulement si tu définis aussi `PIPER_API_KEY` côté serveur Piper)*
5. Redéploie **`AlexIA-Relay-Worker.zip`**.

## Option alternative : GitHub → Render / Railway
1. Pousse ce dossier dans un dépôt GitHub.
2. Connecte le dépôt sur **Render** (*New Web Service* → *Docker*) ou **Railway** (*Deploy from GitHub*).
3. Récupère l'URL `https://...` générée et mets-la dans **`PIPER_TTS_URL`** sur Cloudflare.

## Test rapide
- `GET /health` → vérifie que le serveur tourne.
- `GET /voices` → liste les 10 voix disponibles.
- `POST /` avec `{"text": "Bonjour Alex IA", "voice": "fr_FR-siwis-medium"}` → renvoie un audio WAV.
