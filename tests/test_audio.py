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


@pytest.fixture
def no_keys(monkeypatch):
    for k in ("GEMINI_TTS", "GEMINI_API_KEY", "GOOGLE_TTS_API_KEY", "AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION",
              "ELEVENLAB_KEY", "ELEVENLABS_API_KEY", "ELEVENLABS_MODEL", "TTS_ORDER"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(audio, "RETRY_DELAYS", (0, 0))
    audio._elevenlabs_model_cache.clear()


def test_provider_choice(no_keys, monkeypatch):
    assert audio.tts_provider() is None and not audio.tts_configured()
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "c")
    assert audio.tts_provider() == "cloud" and audio.default_voice().startswith("th-TH")
    monkeypatch.setenv("GEMINI_TTS", "g")
    assert audio.tts_provider() == "gemini" and audio.default_voice() == "Kore"


def test_tts_cache_path_depends_on_text_and_voice(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "g")
    a = audio.tts_cache_path(tmp_path, "สวัสดี", "Kore")
    assert a.suffix == ".wav" and a == audio.tts_cache_path(tmp_path, "สวัสดี", "Kore")
    assert a != audio.tts_cache_path(tmp_path, "สวัสดี", "Puck")
    assert a != audio.tts_cache_path(tmp_path, "สวัสดีครับ", "Kore")


def gemini_reply(audio_bytes: bytes, mime="audio/wav"):
    return json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {
        "mimeType": mime, "data": base64.b64encode(audio_bytes).decode()}}]}}]}).encode()


def silence(seconds: float) -> bytes:
    return audio._pcm_to_wav(b"\x00\x00" * int(24000 * seconds))


def http_error(req, code):
    return urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(b"{}"))


def test_gemini_sends_text_only_and_caches(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    sent = []

    def opener(req, timeout=None):
        sent.append((req.full_url, req.get_header("X-goog-api-key"), json.loads(req.data)))
        return FakeResponse(gemini_reply(silence(1.0)))

    out = tmp_path / "a.wav"
    audio.synthesize("ฉันชื่อมายา", out, "Kore", opener=opener)
    audio.synthesize("ฉันชื่อมายา", out, "Kore", opener=opener)
    assert len(sent) == 1 and audio.duration(out) == pytest.approx(1.0, abs=0.05)
    url, key, body = sent[0]
    assert audio.GEMINI_MODELS[0] in url and key == "G"
    assert body["contents"][0]["parts"][0]["text"] == "ฉันชื่อมายา"
    assert body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Kore"


def test_gemini_raw_pcm_is_wrapped(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    out = tmp_path / "a.wav"
    audio.synthesize("ข้อความ", out, opener=lambda req, timeout=None: FakeResponse(
        gemini_reply(b"\x01\x00" * 24000, "audio/L16;codec=pcm;rate=24000")))
    assert out.read_bytes()[:4] == b"RIFF" and abs(audio.duration(out) - 1.0) < 0.05


def test_gemini_retries_busy_server(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    calls = []

    def opener(req, timeout=None):
        calls.append(1)
        if len(calls) < 3:
            raise http_error(req, 503)
        return FakeResponse(gemini_reply(silence(0.5)))
    audio.synthesize("x", tmp_path / "a.wav", opener=opener)
    assert len(calls) == 3


def test_gemini_falls_back_to_next_model_on_quota(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1", "m2"])
    urls = []

    def opener(req, timeout=None):
        urls.append(req.full_url)
        if "/m1:" in req.full_url:
            raise http_error(req, 429)
        return FakeResponse(gemini_reply(silence(0.5)))
    audio.synthesize("x", tmp_path / "a.wav", opener=opener)
    assert [u.split("/models/")[1].split(":")[0] for u in urls] == ["m1", "m2"]


def test_gemini_never_spends_a_second_request_on_an_improvised_clip(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1", "m2"])
    text = "ก" * 40  # limit = 40/10*1.5+1.5 = 7.5 s
    calls = []

    def opener(req, timeout=None):
        calls.append(req.full_url)
        return FakeResponse(gemini_reply(silence(25)))
    with pytest.raises(audio.AudioError, match="no usable clip"):
        audio.synthesize(text, tmp_path / "a.wav", opener=opener)
    assert len(calls) == 1  # no retry on m1, no second model


def test_improvised_gemini_clip_goes_to_vachana(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    monkeypatch.setenv("VACHANA_ENABLED", "1")
    monkeypatch.setattr(audio, "_vachana_available", lambda: True)
    monkeypatch.setattr(audio, "_vachana", lambda text, voice=None: silence(2))
    out = audio.synthesize("ก" * 40, tmp_path / "a.wav", opener=lambda req, timeout=None: FakeResponse(gemini_reply(silence(25))))
    assert audio.duration(out) == pytest.approx(2, abs=0.05)


def test_gemini_all_quotas_used(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "G")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1", "m2"])

    def opener(req, timeout=None):
        raise http_error(req, 429)
    with pytest.raises(audio.AudioError, match="every TTS provider failed.*quota used up on every model"):
        audio.synthesize("x", tmp_path / "a.wav", opener=opener)


def test_cloud_request(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "K")
    sent = []

    def opener(req, timeout=None):
        sent.append(json.loads(req.data))
        return FakeResponse(json.dumps({"audioContent": base64.b64encode(silence(0.2)).decode()}).encode())
    audio.synthesize("ฉันชื่อมายา", tmp_path / "a.wav", opener=opener)
    assert sent[0]["voice"]["languageCode"] == "th-TH" and sent[0]["audioConfig"]["audioEncoding"] == "LINEAR16"


def test_provider_order(no_keys, monkeypatch):
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "c")
    monkeypatch.setenv("AZURE_SPEECH_KEY", "a")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "southeastasia")
    monkeypatch.setenv("GEMINI_TTS", "g")
    assert audio.tts_providers() == ["gemini", "azure", "cloud"]
    monkeypatch.setenv("VACHANA_ENABLED", "1")
    monkeypatch.setattr(audio, "_vachana_available", lambda: True)
    assert audio.tts_providers() == ["gemini", "azure", "cloud", "vachana"]


def test_falls_back_from_gemini_to_azure(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "g")
    monkeypatch.setenv("AZURE_SPEECH_KEY", "AZ")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "southeastasia")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1"])
    seen = []

    def opener(req, timeout=None):
        seen.append(req.full_url)
        if "generativelanguage" in req.full_url:
            raise http_error(req, 429)
        assert req.get_header("Ocp-apim-subscription-key") == "AZ"
        assert req.get_header("X-microsoft-outputformat") == "riff-24khz-16bit-mono-pcm"
        body = req.data.decode()
        assert "th-TH-PremwadeeNeural" in body and "ฉัน &amp; เธอ" in body
        return FakeResponse(silence(0.5))
    out = audio.synthesize("ฉัน & เธอ", tmp_path / "a.wav", opener=opener)
    assert "southeastasia.tts.speech.microsoft.com" in seen[-1] and audio.duration(out) == pytest.approx(0.5, abs=0.05)


def test_error_hides_key(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_TTS", "SECRET")

    def opener(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "x", {}, io.BytesIO(b'{"error": "bad key SECRET"}'))
    with pytest.raises(audio.AudioError) as e:
        audio.synthesize("x", tmp_path / "a.wav", opener=opener)
    assert "SECRET" not in str(e.value) and "403" in str(e.value)


def test_synthesize_requires_a_key(no_keys, tmp_path):
    with pytest.raises(audio.AudioError, match="no TTS key"):
        audio.synthesize("x", tmp_path / "a.wav")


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


def mp3(seconds: float) -> bytes:
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=d={seconds}", "-f", "mp3", "pipe:1"],
                       capture_output=True, check=True)
    return r.stdout


MODELS = [
    {"model_id": "eleven_flash_v2_5", "can_do_text_to_speech": True, "languages": [{"language_id": "en"}]},
    {"model_id": "eleven_v3", "can_do_text_to_speech": True, "languages": [{"language_id": "en"}, {"language_id": "th"}]},
]


def test_elevenlabs_first_picks_thai_model_and_converts_to_wav(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("ELEVENLAB_KEY", "EL")
    monkeypatch.setenv("GEMINI_TTS", "g")
    assert audio.tts_providers() == ["gemini"]          # off by default: free plan is not commercial
    monkeypatch.setenv("TTS_ORDER", "elevenlabs,gemini")
    assert audio.tts_providers() == ["elevenlabs", "gemini"]
    sent = []

    def opener(req, timeout=None):
        sent.append(req)
        if req.full_url.endswith("/models"):
            return FakeResponse(json.dumps(MODELS).encode())
        return FakeResponse(mp3(1.0))
    out = audio.synthesize("ฉันชื่อมายา", tmp_path / "a.wav", eleven_voice="VOICE1", opener=opener)
    tts = sent[-1]
    assert "/text-to-speech/VOICE1?output_format=mp3_44100_128" in tts.full_url
    assert tts.get_header("Xi-api-key") == "EL" and json.loads(tts.data) == {"text": "ฉันชื่อมายา", "model_id": "eleven_v3"}
    assert out.read_bytes()[:4] == b"RIFF" and audio.duration(out) == pytest.approx(1.0, abs=0.1)


def test_elevenlabs_quota_falls_back_to_gemini(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("TTS_ORDER", "elevenlabs,gemini")
    monkeypatch.setenv("ELEVENLAB_KEY", "EL")
    monkeypatch.setenv("GEMINI_TTS", "g")
    monkeypatch.setenv("ELEVENLABS_MODEL", "eleven_v3")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1"])
    hosts = []

    def opener(req, timeout=None):
        hosts.append(req.full_url.split("/")[2])
        if "elevenlabs" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 401, "x", {}, io.BytesIO(b'{"detail":{"status":"quota_exceeded"}}'))
        return FakeResponse(gemini_reply(silence(0.5)))
    audio.synthesize("x", tmp_path / "a.wav", opener=opener)
    assert hosts == ["api.elevenlabs.io", "generativelanguage.googleapis.com"]


def test_elevenlabs_rejects_overlong_clip(no_keys, monkeypatch, tmp_path):
    monkeypatch.setenv("TTS_ORDER", "elevenlabs")
    monkeypatch.setenv("ELEVENLAB_KEY", "EL")
    monkeypatch.setenv("ELEVENLABS_MODEL", "eleven_v3")
    with pytest.raises(audio.AudioError, match="too long"):
        audio.synthesize("สั้น", tmp_path / "a.wav", opener=lambda req, timeout=None: FakeResponse(mp3(20)))


def test_no_thai_model(no_keys, monkeypatch):
    monkeypatch.setenv("ELEVENLAB_KEY", "EL")
    with pytest.raises(audio.AudioError, match="no ElevenLabs model lists Thai"):
        audio.elevenlabs_model(opener=lambda req, timeout=None: FakeResponse(json.dumps(MODELS[:1]).encode()))


def test_tts_order_override(no_keys, monkeypatch):
    monkeypatch.setenv("ELEVENLAB_KEY", "EL")
    monkeypatch.setenv("GEMINI_TTS", "g")
    monkeypatch.setenv("TTS_ORDER", "gemini,elevenlabs")
    assert audio.tts_providers() == ["gemini", "elevenlabs"]


def test_speech_check_rejects_and_falls_back(no_keys, monkeypatch, tmp_path):
    """With SPEECH_CHECK=1, a Gemini clip that does not say the text goes to the next provider
    without spending a second Gemini request."""
    monkeypatch.setenv("GEMINI_TTS", "g")
    monkeypatch.setenv("SPEECH_CHECK", "1")
    monkeypatch.setattr(audio, "GEMINI_MODELS", ["m1"])
    monkeypatch.setattr(audio, "_vachana_available", lambda: True)
    monkeypatch.setenv("VACHANA_ENABLED", "1")
    monkeypatch.setattr(audio, "_vachana", lambda text, voice=None: silence(0.4))
    calls = {"gemini": 0, "whisper": 0}

    def opener(req, timeout=None):
        if "audio/transcriptions" in req.full_url:
            calls["whisper"] += 1
            assert b'name="language"' in req.data and b"whisper-large-v3" in req.data
            # the Gemini transcript is wrong, the Vachana one matches
            return FakeResponse("อ่านด้วยน้ำเสียงลึกลับ".encode() if calls["whisper"] == 1 else "ฉันชื่อมายา".encode())
        calls["gemini"] += 1
        return FakeResponse(gemini_reply(silence(0.5)))
    out = audio.synthesize("ฉันชื่อมายา", tmp_path / "a.wav", opener=opener)
    assert calls == {"gemini": 1, "whisper": 2}  # Gemini is not asked twice
    assert audio.duration(out) == pytest.approx(0.4, abs=0.05)


def test_speech_check_unavailable_keeps_clip(no_keys, monkeypatch):
    monkeypatch.setenv("SPEECH_CHECK", "1")

    def opener(req, timeout=None):
        raise urllib.error.URLError("down")
    assert audio.speech_match("x", b"RIFF", opener=opener) is None


def test_speech_match_scores(monkeypatch):
    monkeypatch.setenv("SPEECH_CHECK", "1")
    same = audio.speech_match("ฉันชื่อ มายา!", b"x", opener=lambda req, timeout=None: FakeResponse("ฉันชื่อมายา".encode()))
    assert same == 1.0


def speech_like(pattern: list[tuple[float, bool]], rate: int = 24000) -> bytes:
    """A WAV of tone (True) and silence (False) stretches, standing in for spoken lines and pauses."""
    import numpy as np
    parts = []
    for sec, loud in pattern:
        t = np.arange(int(sec * rate)) / rate
        parts.append((8000 * np.sin(2 * np.pi * 300 * t)) if loud else np.zeros(len(t)))
    return audio._pcm_to_wav(np.concatenate(parts).astype("<i2").tobytes(), rate)


def test_split_speech_cuts_at_the_long_pauses():
    # three lines; a short breath inside line 2 must not become a cut
    wav = speech_like([(0.2, False), (2.0, True), (0.7, False), (1.0, True), (0.15, False), (1.0, True),
                       (0.7, False), (2.0, True), (0.2, False)])
    clips = audio.split_speech(wav, ["ก" * 20, "ข" * 20, "ค" * 20])
    lengths = [audio.wav_seconds(c) for c in clips]
    assert len(clips) == 3
    assert abs(lengths[0] - 2.0) < 0.15 and abs(lengths[1] - 2.15) < 0.15 and abs(lengths[2] - 2.0) < 0.15


def test_split_speech_needs_enough_pauses():
    with pytest.raises(audio.AudioError):
        audio.split_speech(speech_like([(2.0, True)]), ["a", "b"])


def test_gemini_episode_makes_one_request_per_voice(no_keys, monkeypatch):
    monkeypatch.setenv("GEMINI_TTS", "k")
    sent = []
    two = speech_like([(1.0, True), (0.6, False), (1.0, True)])
    one = speech_like([(1.0, True)])

    def opener(req, timeout=None):
        body = json.loads(req.data)
        sent.append(body)
        return FakeResponse(gemini_reply(two if "\n\n" in body["contents"][0]["parts"][0]["text"] else one))

    clips = audio.gemini_episode(["ผมชื่อขจี", "ข้าคือเจ้าที่", "ผมไปแล้วนะ"], ["Puck", "Charon", "Puck"], opener=opener)
    assert len(sent) == 2 and len(clips) == 3 and all(clips)
    voices = [b["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] for b in sent]
    assert voices == ["Puck", "Charon"]
    assert sent[0]["contents"][0]["parts"][0]["text"] == "ผมชื่อขจี\n\nผมไปแล้วนะ"


def test_gemini_episode_one_voice_reads_paragraphs(no_keys, monkeypatch):
    monkeypatch.setenv("GEMINI_TTS", "k")
    sent = []
    wav = speech_like([(1.0, True), (0.6, False), (1.0, True)])
    audio.gemini_episode(["หนึ่ง", "สอง"], ["Puck", "Puck"],
                         opener=lambda req, timeout=None: sent.append(json.loads(req.data)) or FakeResponse(gemini_reply(wav)))
    assert sent[0]["contents"][0]["parts"][0]["text"] == "หนึ่ง\n\nสอง"
    assert "voiceConfig" in sent[0]["generationConfig"]["speechConfig"]


@pytest.mark.parametrize("name", ["pop", "whoosh", "tick", "boing", "sting", "chime"])
def test_sfx_are_short_and_audible(name):
    import numpy as np
    fx = audio.synth_sfx(name)
    assert 0 < len(fx) / audio.SAMPLE_RATE <= 2.0 and float(np.abs(fx).max()) > 0.1


def test_sfx_track_places_effects_at_scene_starts(tmp_path):
    out = audio.make_sfx_track([{}, {"sfx": "pop"}], [2.0, 2.0], 5.0, tmp_path / "fx.wav")
    assert out and mean_volume(out, 2.0, 0.15) > mean_volume(out, 0.5, 0.5) + 20
    assert audio.make_sfx_track([{}, {}], [2.0, 2.0], 5.0, tmp_path / "none.wav") is None
