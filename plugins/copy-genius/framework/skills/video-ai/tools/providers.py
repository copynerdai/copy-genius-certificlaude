"""Client a consumo per la skill video. Le credenziali restano nel processo."""
from __future__ import annotations

import hashlib
import http.client
import json
import mimetypes
import os
from pathlib import Path
import shutil
import tempfile
import time
from urllib import error, parse, request
import uuid
import wave

HF_API = "https://api.higgsfield.ai"
EL_API = "https://api.elevenlabs.io"
MODEL_LIMITS = {
    "bytedance/seedance-2.0": (4, 15),
    "bytedance/seedance-2.5": (4, 30),
    "kling-video/v3.0/std": (3, 15),
}


class ProviderError(RuntimeError):
    pass


class HTTPFailure(ProviderError):
    def __init__(self, status, operation):
        super().__init__(f"{operation}: HTTP {status}. Controlla servizio, permessi e parametri.")
        self.status = status


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def load_keys(env_file: Path | None = None) -> dict:
    values = os.environ
    if env_file is not None:
        if not Path(env_file).is_file():
            raise ProviderError("File secrets.env non trovato.")
        try:
            from dotenv import dotenv_values
        except ImportError:
            raise ProviderError("Installa python-dotenv per leggere secrets.env.") from None
        values = dotenv_values(env_file, interpolate=False)
    return {k: values[k].strip() for k in ("HF_KEY", "ELEVENLABS_API_KEY")
            if isinstance(values.get(k), str) and values[k].strip()}


def _key(keys, name):
    if not keys.get(name):
        raise ProviderError(f"Credenziale mancante: {name}.")
    return keys[name]


def _https(url):
    if not isinstance(url, str):
        raise ProviderError("Il servizio ha restituito un indirizzo mancante.")
    parts = parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ProviderError("Il servizio ha restituito un indirizzo media non valido.")
    return url


def _open(method, url, headers, operation, data=None):
    req = request.Request(_https(url), data=data, headers=headers, method=method)
    # Non inoltrare il token o i dati di upload a un host indicato da un redirect.
    opener = request.build_opener(_NoRedirect) if headers or method != "GET" else request.build_opener()
    try:
        return opener.open(req, timeout=90)
    except error.HTTPError as exc:
        status = exc.code
        exc.close()
        raise HTTPFailure(status, operation) from None
    except (OSError, http.client.HTTPException, error.URLError):
        raise ProviderError(f"{operation}: connessione interrotta o scaduta.") from None


def _json(method, url, headers, operation, body=None):
    data = None
    if body is not None:
        headers = {**headers, "Content-Type": "application/json"}
        data = json.dumps(body, ensure_ascii=False).encode()
    try:
        with _open(method, url, headers, operation, data) as response:
            value = json.load(response)
    except (OSError, ValueError, http.client.HTTPException):
        raise ProviderError(f"{operation}: risposta incompleta o non valida.") from None
    if not isinstance(value, dict):
        raise ProviderError(f"{operation}: risposta JSON non valida.")
    return value


def list_voices(keys: dict) -> list[dict]:
    headers = {"xi-api-key": _key(keys, "ELEVENLABS_API_KEY")}
    voices = []
    params = {"page_size": 100}
    seen_tokens = set()
    while True:
        page = _json("GET", f"{EL_API}/v2/voices?{parse.urlencode(params)}", headers, "Elenco voci")
        for voice in page["voices"]:
            voices.append({"id": voice["voice_id"], "name": voice["name"], "labels": voice.get("labels") or {}})
        if not page.get("has_more"):
            return voices
        token = page.get("next_page_token")
        if not token or token in seen_tokens:
            raise ProviderError("Elenco voci incompleto: paginazione non valida.")
        seen_tokens.add(token)
        params["next_page_token"] = token


def synthesize(voice: dict, text: str, output: Path, keys: dict) -> None:
    if not isinstance(voice.get("id"), str) or not voice["id"].strip() or not text.strip():
        raise ProviderError("Per generare la voce servono ID e battuta.")
    key = _key(keys, "ELEVENLABS_API_KEY")
    body = {"text": text, "model_id": voice.get("model") or "eleven_multilingual_v2"}
    if voice.get("settings") is not None:
        body["voice_settings"] = voice["settings"]
    headers = {"Content-Type": "application/json", "xi-api-key": key}
    endpoint = f"{EL_API}/v1/text-to-speech/{parse.quote(voice['id'], safe='')}?output_format=pcm_24000"
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory, "audio.wav")
        try:
            with _open("POST", endpoint, headers, "Sintesi ElevenLabs", json.dumps(body).encode()) as response:
                pcm = response.read()
            if not pcm or len(pcm) % 2:
                raise ProviderError("ElevenLabs ha restituito audio PCM incompleto.")
            with wave.open(str(temporary), "wb") as audio:
                audio.setparams((1, 2, 24000, 0, "NONE", ""))
                audio.writeframes(pcm)
        except (OSError, http.client.HTTPException):
            raise ProviderError("Sintesi interrotta. Verifica la cronologia ElevenLabs prima di ripeterla.") from None
        temporary.replace(output)


def validate_video(video: dict) -> None:
    family, _, mode = str(video.get("model", "")).rpartition("/")
    if family not in MODEL_LIMITS or mode not in ("image-to-video", "text-to-video"):
        raise ProviderError("Endpoint video sconosciuto. Usa un modello documentato nella guida della skill.")
    if not isinstance(video.get("prompt"), str) or not video["prompt"].strip():
        raise ProviderError("La scena generata richiede un prompt.")
    low, high = MODEL_LIMITS[family]
    if type(video.get("duration")) is not int or not low <= video["duration"] <= high:
        raise ProviderError(f"La durata per {family} deve essere un intero fra {low} e {high}.")
    image = video.get("image")
    if bool(image) != (mode == "image-to-video") or image is not None and not isinstance(image, str):
        raise ProviderError("L'endpoint image-to-video richiede una reference, text-to-video usa solo il prompt.")
    ratios = ("16:9", "9:16", "1:1") if family.startswith("kling") else ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
    if video.get("aspect_ratio", "9:16") not in ratios:
        raise ProviderError("Formato video non disponibile per questo modello.")
    if "resolution" in video:
        resolutions = ["480p", "720p", "1080p"] if family.startswith("bytedance") else []
        if family == "bytedance/seedance-2.0":
            resolutions.append("4k")
        if video["resolution"] not in resolutions:
            raise ProviderError("Risoluzione non disponibile per questo modello.")


def _reference(project, value):
    root = project.resolve()
    path = (root / value).resolve()
    if Path(value).is_absolute() or not path.is_relative_to(root) or not path.is_file():
        raise ProviderError("La reference deve essere un file nella cartella progetto.")
    mime = mimetypes.guess_type(path.name)[0]
    if mime not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        raise ProviderError("La reference deve essere JPEG, PNG, WebP o GIF.")
    return path, mime


def _upload(path, mime, headers):
    slot = _json("POST", f"{HF_API}/files/generate-upload-url", headers, "Preparazione reference", {"content_type": mime})
    public_url = _https(slot.get("public_url"))
    upload_headers = {"Content-Type": mime, **(slot.get("upload_headers") or {}), "Content-Length": str(path.stat().st_size)}
    with path.open("rb") as source, _open("PUT", slot.get("upload_url"), upload_headers, "Upload reference", source):
        pass
    return public_url


def _save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory, "request.json")
        temporary.write_text(json.dumps(state), encoding="utf-8")
        temporary.replace(path)


def _poll(request_id, headers, status_path=None):
    endpoint = HF_API + (status_path or f"/requests/{parse.quote(request_id, safe='')}/status")
    deadline = time.monotonic() + 1800
    delay = 2
    while time.monotonic() < deadline:
        try:
            status = _json("GET", endpoint, headers, "Stato Higgsfield")
        except HTTPFailure as exc:
            if exc.status < 500 and exc.status != 429:
                raise
        except ProviderError:
            pass  # Le letture possono essere ripetute senza riavviare il lavoro.
        else:
            phase = status.get("status")
            if phase == "completed":
                return _https((status.get("video") or {}).get("url"))
            if phase in ("failed", "nsfw", "canceled"):
                raise ProviderError(f"Higgsfield: richiesta {request_id}, stato {phase}.")
            if phase not in ("queued", "in_progress"):
                raise ProviderError(f"Stato imprevisto per la richiesta {request_id}.")
        time.sleep(delay)
        delay = min(delay * 1.5, 10)
    raise ProviderError(f"Attesa Higgsfield scaduta. Riprendi la richiesta {request_id} con lo stesso piano.")


def _download(url, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory, "clip.mp4")
        try:
            with _open("GET", url, {}, "Download clip") as response, temporary.open("wb") as target:
                shutil.copyfileobj(response, target)
                expected = response.headers.get("Content-Length")
            size = temporary.stat().st_size
            if size == 0 or expected and expected.isdigit() and size != int(expected):
                raise ProviderError("Clip incompleta. Riprendi il download con lo stesso piano.")
        except (OSError, http.client.HTTPException):
            raise ProviderError("Download interrotto. Riprendi la richiesta con lo stesso piano.") from None
        temporary.replace(output)


def generate_video(video: dict, project: Path, output: Path, keys: dict, state_path: Path) -> None:
    """Un solo chiamante per state_path (il lotto serializza ogni progetto)."""
    validate_video(video)
    model = video["model"]
    headers = {"Authorization": "Key " + _key(keys, "HF_KEY")}
    body = {"prompt": video["prompt"], "duration": video["duration"]}
    if model.startswith("bytedance/"):
        body.update(resolution=video.get("resolution", "720p"), generate_audio=False)
    else:
        body["sound"] = "off"
    fingerprint = hashlib.sha256()
    if video.get("image"):
        image, mime = _reference(project, video["image"])
        with image.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                fingerprint.update(chunk)
    else:
        body["aspect_ratio"] = video.get("aspect_ratio", "9:16")
    fingerprint.update(json.dumps([model, body], sort_keys=True).encode())
    signature = fingerprint.hexdigest()
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("signature") != signature:
            raise ProviderError("Lo stato appartiene a parametri diversi. Assegna un nuovo task alla modifica.")
    else:
        state = {"signature": signature, "idempotency": str(uuid.uuid4())}
        if video.get("image"):
            image_url = _upload(image, mime, headers)
            # Conservare l'input necessario al replay solo se è un URL pubblico stabile.
            parts = parse.urlsplit(image_url)
            if not parts.query and not parts.fragment:
                state["public_image"] = image_url
            body["image_url"] = image_url
        _save_state(state_path, state)

    if not state.get("request_id"):
        if video.get("image") and "image_url" not in body:
            if not state.get("public_image"):
                raise ProviderError("Verifica il job nella dashboard Higgsfield: URL temporaneo e ricevuta mancante.")
            body["image_url"] = state["public_image"]
        reply = _json("POST", f"{HF_API}/{model}", {**headers, "Idempotency-Key": state["idempotency"]},
                      "Generazione Higgsfield", body)
        if not isinstance(reply.get("request_id"), str) or not reply["request_id"]:
            raise ProviderError("Ricevuta Higgsfield incompleta. Riprendi lo stesso piano.")
        state["request_id"] = reply["request_id"]
        if reply.get("status_url"):
            status = parse.urlsplit(_https(reply["status_url"]))
            if (status.netloc == parse.urlsplit(HF_API).netloc and status.path.startswith("/requests/")
                    and not status.query and not status.fragment):
                state["status_path"] = status.path
        state.pop("public_image", None)
        _save_state(state_path, state)
    _download(_poll(state["request_id"], headers, state.get("status_path")), output)
