import base64
import io
import json
import subprocess
import urllib.error
from pathlib import Path

import pytest

import audio


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def tone(path: Path, seconds: float, freq: int = 440) -> Path:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=f={freq}:d={seconds}",
                    "-ar", "24000", str(path)], check=True)
    return path


def mean_volume(path: Path, start: float, length: float) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(start), "-t", str(length), "-i", str(path),
                        "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    line = next(l for l in r.stderr.splitlines() if "mean_volume" in l)
    return float(line.split("mean_volume:")[1].split("dB")[0])


def test_fit_scenes_stretches_only_for_long_voice():
    assert audio.fit_scenes([8, 8, 8], [5.0, 9.0, None]) == [8, round(audio.VOICE_LEAD_IN + 9 + audio.VOICE_TAIL, 2), 8]


def test_chord_freqs():
    a_minor = audio.chord_freqs("A:m")
    assert round(a_minor[0], 2) == 220.0 and len(a_minor) == 3
    assert round(a_minor[1] / a_minor[0], 3) == round(2 ** (3 / 12), 3)


@pytest.mark.parametrize("genre", sorted(audio.STYLES))
def test_music_is_quiet_and_full_length(genre):
    m = audio.synth_music(genre, 10, sr=8000)
    assert m.shape == (80000, 2)
    assert 0 < abs(m).max() < 2


def test_tts_cache_path_depends_on_text_voice_rate(tmp_path):
    a = audio.tts_cache_path(tmp_path, "สวัสดี", "th-TH-Neural2-C", 1.0)
    assert a == audio.tts_cache_path(tmp_path, "สวัสดี", "th-TH-Neural2-C", 1.0)
    assert a != audio.tts_cache_path(tmp_path, "สวัสดี", "th-TH-Standard-A", 1.0)
    assert a != audio.tts_cache_path(tmp_path, "สวัสดีครับ", "th-TH-Neural2-C", 1.0)


def test_synthesize_sends_thai_request_and_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "K")
    sent = []

    def opener(req, timeout=None):
        sent.append((req.get_header("X-goog-api-key"), json.loads(req.data)))
        return FakeResponse(json.dumps({"audioContent": base64.b64encode(b"mp3data").decode()}).encode())

    out = tmp_path / "a.mp3"
    audio.synthesize("ฉันชื่อมายา", out, "th-TH-Neural2-C", opener=opener)
    audio.synthesize("ฉันชื่อมายา", out, "th-TH-Neural2-C", opener=opener)  # cached: no second call
    assert out.read_bytes() == b"mp3data" and len(sent) == 1
    key, body = sent[0]
    assert key == "K" and body["voice"] == {"languageCode": "th-TH", "name": "th-TH-Neural2-C"}
    assert body["input"]["text"] == "ฉันชื่อมายา"


def test_synthesize_error_hides_key(tmp_path, monkeypatch):
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "SECRET")

    def opener(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "x", {}, io.BytesIO(b'{"error": "bad key SECRET"}'))
    with pytest.raises(audio.AudioError) as e:
        audio.synthesize("x", tmp_path / "a.mp3", opener=opener)
    assert "SECRET" not in str(e.value) and "403" in str(e.value)


def test_synthesize_requires_key(tmp_path, monkeypatch):
    monkeypatch.delenv("GOOGLE_TTS_API_KEY", raising=False)
    assert not audio.tts_configured()
    with pytest.raises(audio.AudioError, match="not set"):
        audio.synthesize("x", tmp_path / "a.mp3")


def test_soundtrack_places_voice_and_ducks_music(tmp_path):
    voices = [tone(tmp_path / "v1.wav", 2.0), None, tone(tmp_path / "v3.wav", 2.0, 660)]
    track = audio.build_soundtrack([{}, {}, {}], [4.0, 4.0, 4.0], 2.0, "SCIFI", tmp_path, voices)
    assert abs(audio.duration(track) - 14.0) < 0.1
    voiced = mean_volume(track, 0.6, 1.5)    # voice 1 plays from 0.35 s
    music_only = mean_volume(track, 5.0, 2.5)  # scene 2 has no voice
    assert voiced > music_only + 3


def test_soundtrack_without_voice_is_music(tmp_path):
    track = audio.build_soundtrack([{}, {}], [3.0, 3.0], 2.0, "HORROR", tmp_path, [None, None])
    assert abs(audio.duration(track) - 8.0) < 0.1
