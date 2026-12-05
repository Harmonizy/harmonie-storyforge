"""Voice-over and background music for StoryForge episodes. Standard library + ffmpeg (+ numpy).

- Voice: Thai narration, one clip per scene, cached in media/tts/. Providers in TTS_ORDER, default
  Gemini TTS, then VachanaTTS (free Thai model on the CPU), then Azure / Google Cloud; ElevenLabs
  only when added to TTS_ORDER. Every clip is checked against its text with Groq Whisper. Gemini TTS (GEMINI_TTS / GEMINI_API_KEY), Azure Speech (AZURE_SPEECH_KEY + AZURE_SPEECH_REGION),
  Google Cloud TTS (GOOGLE_TTS_API_KEY); with none, episodes render with captions and music only.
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
DEFAULT_VOICES = {"elevenlabs": "", "vachana": "", "gemini": "Kore", "azure": os.environ.get("AZURE_TTS_VOICE", "th-TH-PremwadeeNeural"),
                  "cloud": os.environ.get("TTS_VOICE", "th-TH-Neural2-C")}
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


ELEVENLABS_URL = "https://api.elevenlabs.io/v1"
# Nikita (Thai female broadcaster) from the ElevenLabs voice library; Songkran (Thai male narrator)
# is xYmBpJREC3WfqEFpbPvO. A series can set "elevenlabs_voice" in series.json.
ELEVENLABS_VOICE = os.environ.get("ELEVENLABS_VOICE", "8NwLQzLG93MiNxGxKyvC")
ELEVENLABS_MODEL_PREFERENCE = ["eleven_v4", "eleven_v3", "eleven_multilingual_v2"]
_elevenlabs_model_cache: list[str] = []


def _elevenlabs_key() -> str:
    return os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLAB_KEY") or ""


def _vachana_available() -> bool:
    import importlib.util
    return os.environ.get("VACHANA_ENABLED", "1") == "1" and importlib.util.find_spec("vachanatts") is not None


def tts_providers() -> list[str]:
    """Configured TTS providers in fallback order.

    TTS_ORDER, default Gemini, Azure, Google Cloud, and VachanaTTS last (free MIT Thai model, no quota, weakest voice),
    each only if its key is set. ElevenLabs is left out by default (its free
    plan does not allow commercial use); add it to TTS_ORDER on a commercial plan.
    """
    configured = {
        "elevenlabs": bool(_elevenlabs_key()),
        "gemini": bool(_gemini_key()),
        "vachana": _vachana_available(),
        "azure": bool(os.environ.get("AZURE_SPEECH_KEY") and os.environ.get("AZURE_SPEECH_REGION")),
        "cloud": bool(os.environ.get("GOOGLE_TTS_API_KEY")),
    }
    order = [p.strip() for p in os.environ.get("TTS_ORDER", "gemini,azure,cloud,vachana").split(",") if p.strip()]
    return [p for p in order if configured.get(p)]


def tts_provider() -> str | None:
    providers = tts_providers()
    return providers[0] if providers else None


def tts_configured() -> bool:
    return bool(tts_providers())


def default_voice() -> str:
    """The narrator name used for caching and saved-clip matching (ElevenLabs uses its own voice id)."""
    first = next((p for p in tts_providers() if p != "elevenlabs"), "gemini")
    voice = DEFAULT_VOICES.get(first, "Kore")
    return f"eleven:{ELEVENLABS_VOICE}|{voice}" if tts_provider() == "elevenlabs" else voice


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
    """Speech from Gemini TTS: one request per clip, never a retry that spends quota.

    Moves to the next of GEMINI_MODELS only when a model refuses for quota (which costs nothing).
    A clip much longer than its text (the model improvised) is not redone with Gemini: the next
    provider (VachanaTTS, no quota) makes it instead.
    """
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    limit, problems = max_voice_seconds(text), []
    for model in GEMINI_MODELS:
        # One request per clip: a successful request spends quota, so it is never repeated.
        # Only a refused request (quota, HTTP 429), which spends nothing, moves on to the next model.
        try:
            data = _post_json(GEMINI_URL.format(model=model), body, _gemini_key(), f"Gemini TTS {model}", opener)
        except QuotaExceeded as e:
            problems.append(str(e)[:120])
            continue
        try:
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
        except (KeyError, IndexError, TypeError):
            problems.append(f"{model}: no audio in reply")
            break
        audio_bytes = base64.b64decode(part["data"])
        if audio_bytes[:4] != b"RIFF":  # raw 16-bit PCM ("audio/L16;rate=24000")
            audio_bytes = _pcm_to_wav(audio_bytes, int(part.get("mimeType", "").partition("rate=")[2] or 24000))
        secs = wav_seconds(audio_bytes)
        if secs <= limit:
            return audio_bytes
        problems.append(f"{model}: {secs:.1f}s for {len(text)} chars (limit {limit:.1f}s)")
        break  # improvised: do not spend another Gemini request; the next provider takes over
    if problems and all("429" in p for p in problems):
        raise QuotaExceeded("Gemini TTS daily quota used up on every model: " + " | ".join(problems))
    raise AudioError("Gemini TTS gave no usable clip: " + " | ".join(problems))


def _azure(text: str, opener=None) -> bytes:
    from xml.sax.saxutils import escape

    region, key = os.environ["AZURE_SPEECH_REGION"], os.environ["AZURE_SPEECH_KEY"]
    voice = DEFAULT_VOICES["azure"]
    ssml = (f"<speak version='1.0' xml:lang='th-TH'><voice name='{voice}'>{escape(text)}</voice></speak>").encode()
    req = urllib.request.Request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml,
                                 method="POST", headers={"Ocp-Apim-Subscription-Key": key,
                                                         "Content-Type": "application/ssml+xml",
                                                         "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
                                                         "User-Agent": "storyforge"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise QuotaExceeded("Azure TTS HTTP 429 (quota)") from None
        raise AudioError(f"Azure TTS HTTP {e.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AudioError(f"network error talking to Azure TTS ({type(e).__name__})") from None


def _cloud(text: str, opener=None) -> bytes:
    key, voice = os.environ["GOOGLE_TTS_API_KEY"], DEFAULT_VOICES["cloud"]
    body = {"input": {"text": text}, "voice": {"languageCode": voice[:5], "name": voice},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000}}
    data = _post_json(CLOUD_TTS_URL, body, key, "Text-to-Speech", opener)
    if not data.get("audioContent"):
        raise AudioError("Text-to-Speech returned no audio")
    return base64.b64decode(data["audioContent"])


def elevenlabs_model(opener=None) -> str:
    """ELEVENLABS_MODEL, else the first preferred model whose language list includes Thai."""
    if os.environ.get("ELEVENLABS_MODEL"):
        return os.environ["ELEVENLABS_MODEL"]
    if _elevenlabs_model_cache:
        return _elevenlabs_model_cache[0]
    req = urllib.request.Request(f"{ELEVENLABS_URL}/models", headers={"xi-api-key": _elevenlabs_key()})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=60) as resp:
            models = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise AudioError(f"ElevenLabs models HTTP {e.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AudioError(f"network error talking to ElevenLabs ({type(e).__name__})") from None
    thai = {m.get("model_id") for m in models if m.get("can_do_text_to_speech", True)
            and any(l.get("language_id") == "th" for l in m.get("languages") or [])}
    for model in ELEVENLABS_MODEL_PREFERENCE + sorted(thai):
        if model in thai:
            _elevenlabs_model_cache.append(model)
            return model
    raise AudioError("no ElevenLabs model lists Thai")


def _to_wav(data: bytes) -> bytes:
    """Any audio ffmpeg can read -> 24 kHz mono 16-bit WAV (via a file: a piped WAV has no length)."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in", Path(tmp) / "out.wav"
        src.write_bytes(data)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-ac", "1",
                            "-ar", "24000", str(dst)], capture_output=True)
        if r.returncode != 0 or not dst.exists():
            raise AudioError("could not decode ElevenLabs audio")
        return dst.read_bytes()


def _elevenlabs(text: str, voice: str | None = None, opener=None) -> bytes:
    body = {"text": text, "model_id": elevenlabs_model(opener)}
    req = urllib.request.Request(f"{ELEVENLABS_URL}/text-to-speech/{voice or ELEVENLABS_VOICE}?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"xi-api-key": _elevenlabs_key(), "Content-Type": "application/json",
                                          "Accept": "audio/mpeg"})
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            with (opener or urllib.request.urlopen)(req, timeout=180) as resp:
                audio_bytes = _to_wav(resp.read())
            break
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode(errors="replace")
            if e.code in (401, 402, 429) and ("quota" in detail or "credit" in detail or e.code != 401):
                raise QuotaExceeded(f"ElevenLabs HTTP {e.code} (quota): {detail[:150]}") from None
            if e.code >= 500 and attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise AudioError(f"ElevenLabs HTTP {e.code}: {detail[:150]}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise AudioError(f"network error talking to ElevenLabs ({type(e).__name__})") from None
    secs = wav_seconds(audio_bytes)
    if secs > max_voice_seconds(text):
        raise AudioError(f"ElevenLabs clip {secs:.1f}s is too long for {len(text)} chars")
    return audio_bytes


VACHANA_VOICE = os.environ.get("VACHANA_VOICE", "th_f_2")  # th_f_1, th_f_2, th_m_1, th_m_2
VACHANA_DIR = Path(os.environ.get("VACHANA_DIR", Path(__file__).resolve().parent / "media" / "vachana"))


def _vachana(text: str, voice: str | None = None) -> bytes:
    """VachanaTTS on the CPU. Its voice model (63 MB) downloads from HuggingFace on first use."""
    import tempfile

    VACHANA_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "v.wav"
        code = "import sys; from vachanatts import TTS; TTS(sys.argv[1], voice=sys.argv[2], output=sys.argv[3])"
        r = subprocess.run(["python", "-W", "ignore", "-c", code, text, voice or VACHANA_VOICE, str(out)],
                           cwd=VACHANA_DIR, capture_output=True, text=True, timeout=600)
        if r.returncode != 0 or not out.exists():
            raise AudioError(f"VachanaTTS failed: {(r.stderr or r.stdout).strip()[-200:]}")
        return _to_wav(out.read_bytes())


WHISPER_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MIN_SPEECH_MATCH = float(os.environ.get("MIN_SPEECH_MATCH", "0.8"))


def _normalise(s: str) -> str:
    import re
    return re.sub(r"[\s\W_]+", "", s)


def speech_match(text: str, audio_bytes: bytes, opener=None) -> float | None:
    """How closely Groq Whisper's transcript of the clip matches the narration (0-1).

    None when the check cannot run (Groq unreachable or not configured): the clip is then kept.
    It catches a TTS model reading its instructions aloud, improvising or garbling words.
    """
    import difflib
    import uuid

    if os.environ.get("SPEECH_CHECK", "0") != "1":  # off by default: the owner wants no test calls
        return None
    boundary = uuid.uuid4().hex
    fields = [("model", "whisper-large-v3"), ("language", "th"), ("response_format", "text")]
    body = b"".join(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
                    for k, v in fields)
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"clip.wav\"\r\n"
             "Content-Type: audio/wav\r\n\r\n").encode() + audio_bytes + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(WHISPER_URL, data=body, method="POST",
                                 headers={"Authorization": "Bearer proxy-injected",
                                          "Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=120) as resp:
            transcript = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    return difflib.SequenceMatcher(None, _normalise(text), _normalise(transcript)).ratio()


def synthesize(text: str, out: Path, voice: str | None = None, rate: float = 1.0, opener=None,
               eleven_voice: str | None = None, vachana_voice: str | None = None) -> Path:
    """Thai speech for `text` as WAV at `out`, cached on disk.

    Providers are tried in TTS_ORDER (default ElevenLabs, Gemini, Azure, Google Cloud: whichever
    have keys), so a quota or outage at one falls through to the next. `voice` is a Gemini voice
    name and `eleven_voice` an ElevenLabs voice id; Azure and Cloud use AZURE_TTS_VOICE / TTS_VOICE. Gemini gets the text alone: a style note made it improvise.
    """
    if out.exists() and out.stat().st_size > 0:
        return out
    providers = tts_providers()
    if not providers:
        raise AudioError("no TTS key: set ELEVENLAB_KEY, GEMINI_TTS, AZURE_SPEECH_KEY + AZURE_SPEECH_REGION, "
                         "or GOOGLE_TTS_API_KEY")
    problems = []
    for provider in providers:
        for attempt in range(1):  # one try per provider: voice quota is never spent on a redo
            try:
                if provider == "elevenlabs":
                    audio_bytes = _elevenlabs(text, eleven_voice, opener)
                elif provider == "gemini":
                    gemini_voice = (voice or "").rsplit("|", 1)[-1] or DEFAULT_VOICES["gemini"]
                    audio_bytes = _gemini(text, gemini_voice, opener)
                elif provider == "vachana":
                    audio_bytes = _vachana(text, vachana_voice)
                elif provider == "azure":
                    audio_bytes = _azure(text, opener)
                else:
                    audio_bytes = _cloud(text, opener)
            except AudioError as e:
                problems.append(str(e)[:200])
                break
            match = speech_match(text, audio_bytes, opener)
            if match is not None and match < MIN_SPEECH_MATCH:
                problems.append(f"{provider}: speech check {match:.2f} < {MIN_SPEECH_MATCH}")
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(audio_bytes)
            return out
    raise AudioError("every TTS provider failed: " + " || ".join(problems))


def tts_cache_path(cache_dir: Path, text: str, voice: str, rate: float = 1.0) -> Path:
    digest = hashlib.sha256(f"{','.join(tts_providers())}|{voice}|{rate}|{text}".encode()).hexdigest()[:20]
    return cache_dir / f"{digest}.wav"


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
