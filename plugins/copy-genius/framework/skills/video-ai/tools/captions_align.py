"""Align approved copy to local Whisper word times. Manual cues can override the result."""
from difflib import SequenceMatcher
from functools import lru_cache
import os
import re
import subprocess


@lru_cache(maxsize=1)
def _model():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ValueError("Per caption_timing=speech installa faster-whisper oppure prepara captions con tempi espliciti.") from exc
    return WhisperModel(os.environ.get("COPYGENIUS_WHISPER_MODEL", "small"), device="cpu", compute_type="int8")


def _key(word):
    return re.sub(r"[\W_]+", "", word.casefold())


def align_captions(text, audio, duration, language="it"):
    tokens = text.split()
    if not tokens:
        return []
    model = _model()
    import numpy as np
    # Decode with the same FFmpeg used by the renderer, including audio embedded in video.
    data = subprocess.check_output([
        "ffmpeg", "-v", "error", "-nostdin", "-i", str(audio), "-map", "0:a:0",
        "-t", str(duration), "-ac", "1", "-ar", "16000", "-f", "f32le", "-",
    ])
    samples = np.frombuffer(data, dtype="<f4")
    segments, _ = model.transcribe(samples, language=language, word_timestamps=True)
    heard = [w for seg in segments for w in (seg.words or []) if _key(w.word) and w.start < duration]
    match = SequenceMatcher(None, [_key(w) for w in tokens], [_key(w.word) for w in heard], autojunk=False)
    spans = [None] * len(tokens)
    for a, b, count in match.get_matching_blocks():
        for i in range(count):
            word = heard[b+i]
            spans[a+i] = (max(0., word.start), min(duration, word.end))
    if sum(span is not None for span in spans) < len(tokens) / 2:
        raise ValueError("La voce non corrisponde abbastanza al copy. Controlla traccia, testo o tempi espliciti.")
    cursor = 0
    while cursor < len(spans):
        if spans[cursor] is not None:
            cursor += 1
            continue
        end = cursor + 1
        while end < len(spans) and spans[end] is None:
            end += 1
        left = spans[cursor - 1][1] if cursor else 0.
        right = spans[end][0] if end < len(spans) else duration
        step = max(0., right - left) / (end - cursor)
        for index in range(cursor, end):
            spans[index] = (left + step * (index-cursor), left + step * (index-cursor+1))
        cursor = end
    cues = []
    start = 0
    for i, token in enumerate(tokens):
        if (i == len(tokens)-1 or i-start >= 3 or token.endswith((".", "?", "!", ",", ":"))
                or spans[i+1][0] - spans[i][1] > 0.5):
            a, b = spans[start][0], spans[i][1]
            if b <= a:
                raise ValueError("Allineamento incerto: specifica i tempi della battuta in captions.")
            cues.append({"text": " ".join(tokens[start:i+1]), "start": a, "end": b})
            start = i + 1
    return cues
