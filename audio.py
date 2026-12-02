"""Voice-over and background music for StoryForge episodes. Standard library + ffmpeg (+ numpy).

- Voice: Thai narration, one clip per scene, cached in media/tts/. Uses Gemini TTS when
  GEMINI_TTS (or GEMINI_API_KEY) is set, otherwise Google Cloud Text-to-Speech when
  GOOGLE_TTS_API_KEY is set; with neither, episodes render with captions and music only.
- Music: an original, quiet score synthesised with numpy from a per-genre chord progression
  (pads plus a soft arpeggio), ducked under the voice.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import subprocess
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

CLOUD_TTS_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Tried in order; each has its own free-tier quota (10 requests/day/model), so the next model takes
# over when one is exhausted.
GEMINI_MODELS = [m.strip() for m in os.environ.get(
    "GEMINI_TTS_MODELS", "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts").split(",") if m.strip()]
THAI_CHARS_PER_SECOND = 10.0  # measured 9.6-11.8 chars/s with Gemini TTS; overruns ran 2-3x longer
DEFAULT_VOICES = {"gemini": "Kore", "cloud": os.environ.get("TTS_VOICE", "th-TH-Neural2-C")}
RETRY_DELAYS = (3, 8)  # seconds between attempts on 429/5xx
VOICE_LEAD_IN = 0.35   # seconds of silence before a scene's voice starts
VOICE_TAIL = 0.6       # seconds kept after the voice ends before the next scene
SAMPLE_RATE = 44100


class AudioError(Exception):
    pass


class QuotaExceeded(AudioError):
    pass


# --------------------------------------------------------------------------- voice

def _gemini_key() -> str:
    return os.environ.get("GEMINI_TTS") or os.environ.get("GEMINI_API_KEY") or ""


def tts_provider() -> str | None:
    if _gemini_key():
        return "gemini"
    if os.environ.get("GOOGLE_TTS_API_KEY"):
        return "cloud"
    return None


def tts_configured() -> bool:
    return tts_provider() is not None


def default_voice() -> str:
    return DEFAULT_VOICES.get(tts_provider() or "cloud", "Kore")


def _post_json(url: str, body: dict, key: str, label: str, opener=None) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-Goog-Api-Key": key})
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            with (opener or urllib.request.urlopen)(req, timeout=180) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode(errors="replace").replace(key, "***")
            if e.code == 429:
                raise QuotaExceeded(f"{label} HTTP 429 (quota): {detail}") from None
            if e.code in (500, 502, 503, 504) and attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise AudioError(f"{label} HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise AudioError(f"network error talking to {label} ({type(e).__name__})") from None
    raise AudioError(f"{label}: no response")


def _pcm_to_wav(pcm: bytes, rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def max_voice_seconds(text: str) -> float:
    """Longer than this means the TTS model said more than the text (it sometimes improvises)."""
    return len(text) / THAI_CHARS_PER_SECOND * 1.5 + 1.5


def wav_seconds(data: bytes) -> float:
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / w.getframerate()


def _gemini(text: str, voice: str, opener=None) -> bytes:
    """Speech from Gemini TTS, falling back across GEMINI_MODELS on quota errors and retrying
    when a clip runs much longer than the text (the model added words of its own)."""
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    limit, problems = max_voice_seconds(text), []
    for model in GEMINI_MODELS:
        for _ in range(2):
            try:
                data = _post_json(GEMINI_URL.format(model=model), body, _gemini_key(), f"Gemini TTS {model}", opener)
            except QuotaExceeded as e:
                problems.append(str(e)[:120])
                break  # this model's quota is used up: next model
            try:
                part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            except (KeyError, IndexError, TypeError):
                problems.append(f"{model}: no audio in reply")
                continue
            audio_bytes = base64.b64decode(part["data"])
            if audio_bytes[:4] != b"RIFF":  # raw 16-bit PCM ("audio/L16;rate=24000")
                audio_bytes = _pcm_to_wav(audio_bytes, int(part.get("mimeType", "").partition("rate=")[2] or 24000))
            secs = wav_seconds(audio_bytes)
            if secs <= limit:
                return audio_bytes
            problems.append(f"{model}: {secs:.1f}s for {len(text)} chars (limit {limit:.1f}s)")
    if problems and all("429" in p for p in problems):
        raise QuotaExceeded("Gemini TTS daily quota used up on every model: " + " | ".join(problems))
    raise AudioError("Gemini TTS gave no usable clip: " + " | ".join(problems))


def synthesize(text: str, out: Path, voice: str | None = None, rate: float = 1.0, opener=None) -> Path:
    """Thai speech for `text` at `out` (WAV from Gemini, MP3 from Cloud TTS). Cached on disk.

    Gemini gets the text alone: a style note in the prompt made it improvise extra lines.
    """
    if out.exists() and out.stat().st_size > 0:
        return out
    provider = tts_provider()
    if provider is None:
        raise AudioError("no TTS key: set GEMINI_TTS or GOOGLE_TTS_API_KEY")
    voice = voice or default_voice()
    if provider == "gemini":
        audio_bytes = _gemini(text, voice, opener)
    else:
        key = os.environ["GOOGLE_TTS_API_KEY"]
        body = {"input": {"text": text}, "voice": {"languageCode": voice[:5], "name": voice},
                "audioConfig": {"audioEncoding": "MP3", "speakingRate": rate, "sampleRateHertz": 24000}}
        data = _post_json(CLOUD_TTS_URL, body, key, "Text-to-Speech", opener)
        if not data.get("audioContent"):
            raise AudioError("Text-to-Speech returned no audio")
        audio_bytes = base64.b64decode(data["audioContent"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(audio_bytes)
    return out


def tts_cache_path(cache_dir: Path, text: str, voice: str, rate: float = 1.0) -> Path:
    provider = tts_provider() or "none"
    digest = hashlib.sha256(f"{provider}|{voice}|{rate}|{text}".encode()).hexdigest()[:20]
    return cache_dir / f"{digest}.{'wav' if provider == 'gemini' else 'mp3'}"


def duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise AudioError(f"cannot read duration of {path.name}") from None


def fit_scenes(planned: list[float], voice_lengths: list[float | None]) -> list[float]:
    """Scene durations long enough for each scene's voice (never shorter than planned)."""
    return [round(max(p, VOICE_LEAD_IN + v + VOICE_TAIL) if v else p, 2) for p, v in zip(planned, voice_lengths)]


# --------------------------------------------------------------------------- music

NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}

# chords (root note, quality), seconds per chord, arpeggio step in seconds (0 = none), pad level
STYLES = {
    "SCIFI":   (["A:m", "F:M", "C:M", "G:M"], 4.0, 0.5, 1.0),
    "MYSTERY": (["E:m", "C:M", "A:m", "B:m"], 4.0, 0.75, 1.0),
    "HORROR":  (["D:m", "D:m", "A#:M", "A:sus"], 6.0, 1.5, 1.2),
    "FANTASY": (["D:M", "A:M", "B:m", "G:M"], 4.0, 0.5, 1.0),
    "COMEDY":  (["C:M", "G:M", "A:m", "F:M"], 2.0, 0.25, 0.7),
}
QUALITY = {"M": (0, 4, 7), "m": (0, 3, 7), "sus": (0, 5, 7)}


def chord_freqs(name: str, octave: int = 3) -> list[float]:
    root, quality = name.split(":")
    base = 12 * (octave + 1) + NOTE[root]  # MIDI number
    return [440 * 2 ** ((base + i - 69) / 12) for i in QUALITY[quality]]


def synth_music(genre: str, seconds: float, sr: int = SAMPLE_RATE):
    """A quiet original score as a float32 stereo numpy array: pads plus a soft arpeggio."""
    import numpy as np

    chords, step, arp, pad = STYLES.get(genre, STYLES["MYSTERY"])
    n = int(seconds * sr)
    out = np.zeros(n, dtype=np.float32)
    for i in range(math.ceil(seconds / step) + 1):
        freqs = chord_freqs(chords[i % len(chords)])
        a, b = max(0, int((i * step - 1) * sr)), min(n, int(((i + 1) * step + 1) * sr))
        if a >= b:
            break
        t = np.arange(a, b, dtype=np.float32) / sr
        env = np.sin(np.pi * np.clip((np.arange(b - a) / max(1, b - a)), 0, 1)) ** 2
        tone = sum(np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t) for f in freqs)
        out[a:b] += (0.05 * pad * env * tone).astype(np.float32)
        if arp:
            for j in range(int(round(step / arp))):
                s0 = int((i * step + j * arp) * sr)
                s1 = min(n, s0 + int(2 * sr))
                if s0 >= n:
                    break
                tt = np.arange(s1 - s0, dtype=np.float32) / sr
                f = freqs[j % 3] * 2
                note = np.exp(-3 * tt) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
                out[s0:s1] += (0.045 * note).astype(np.float32)
    # a little stereo width: right channel delayed 12 ms
    d = int(0.012 * sr)
    right = np.concatenate([np.zeros(d, dtype=np.float32), out[:-d]])
    return np.stack([out, right], axis=1)


def write_wav(path: Path, stereo, sr: int = SAMPLE_RATE) -> None:
    import wave
    import numpy as np

    peak = float(np.abs(stereo).max()) or 1.0
    pcm = (stereo / peak * 0.8 * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def make_music(genre: str, seconds: float, out: Path) -> Path:
    raw = out.with_name(out.stem + "-dry.wav")
    write_wav(raw, synth_music(genre, seconds))
    try:
        _ff(["-i", str(raw), "-af",
             "aecho=0.8:0.6:120|260:0.3|0.2,lowpass=f=5000,highpass=f=60,"
             f"afade=in:st=0:d=2,afade=out:st={max(0, seconds - 3):.2f}:d=3",
             "-t", f"{seconds:.2f}", str(out)])
    finally:
        raw.unlink(missing_ok=True)
    return out


# --------------------------------------------------------------------------- mix

def _ff(args: list[str]) -> None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise AudioError(f"ffmpeg failed: {r.stderr.strip()[-500:]}")


def build_soundtrack(scenes: list[dict], durations: list[float], end_seconds: float, genre: str,
                     work: Path, voices: list[Path | None]) -> Path:
    """Voice clips placed at their scene starts over ducked music, as one WAV track."""
    total = sum(durations) + end_seconds
    music = make_music(genre, total, work / "music.wav")
    out = work / "soundtrack.wav"
    inputs, delays, start = ["-i", str(music)], [], 0.0
    for d, v in zip(durations, voices):
        if v:
            inputs += ["-i", str(v)]
            delays.append(start + VOICE_LEAD_IN)
        start += d
    if not delays:
        _ff(["-i", str(music), "-af", "volume=0.9", str(out)])
        return out
    parts = [f"[{i + 1}]aresample={SAMPLE_RATE},adelay={int(t * 1000)}:all=1[v{i}]" for i, t in enumerate(delays)]
    labels = "".join(f"[v{i}]" for i in range(len(delays)))
    graph = ";".join(parts) + (
        f";{labels}amix=inputs={len(delays)}:normalize=0,apad=whole_dur={total:.2f},"
        "loudnorm=I=-16:TP=-1.5:LRA=11,asplit=2[voice][key]"
        ";[0]volume=0.55[bed];[bed][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked]"
        ";[ducked][voice]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]"
    )
    _ff([*inputs, "-filter_complex", graph, "-map", "[out]", "-t", f"{total:.2f}", "-ac", "2", str(out)])
    return out
