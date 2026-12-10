import io
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import storyforge as sf

REPO_SERIES = Path(sf.__file__).parent / "series"


@pytest.fixture
def data(tmp_path, monkeypatch):
    """A private copy of series/ so tests never touch the real files."""
    target = tmp_path / "series"
    shutil.copytree(REPO_SERIES, target, ignore=shutil.ignore_patterns("ep[0-9]*.json", "art", "voice"))
    monkeypatch.setattr(sf, "SERIES_DIR", target)
    # the tests use the-13th-door as their sample series, whatever its real status is today
    f = target / "the-13th-door" / "series.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["status"] = "active"
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return target


def make_episode(**over):
    ep = {
        "number": 1, "title": "t", "status": "draft", "continues_from": None,
        "scenes": [{"narration": f"n{i}", "visual_prompt": f"v{i}", "duration_seconds": 10} for i in range(8)],
        "choices": [{"label": l, "text": f"choice {l}"} for l in "ABC"],
        "character_deaths": [], "quality": None,
    }
    ep.update(over)
    return ep


GOOD_REVIEW = {"approved": True, "scores": {"originality": 9, "consistency": 9, "hook": 10, "thai_quality": 9}, "issues": []}
GOOD_VISUAL = {"approved": True, "scores": {"readability": 8, "staging": 9, "color": 8, "character": 9, "motion": 8}, "issues": []}
OLD_REVIEW = {"approved": True, "scores": {"originality": 7, "consistency": 9, "hook": 8, "thai_quality": 8}, "issues": []}


# ---------------------------------------------------------------- repository data

def test_repository_files_are_valid():
    assert sf.validate_all() == {}


# ---------------------------------------------------------------- votes

@pytest.mark.parametrize("text,expected", [
    ("A", "A"), ("เลือก B", "B"), ("c!", "C"), ("ตอบ (C) ครับ", "C"),
    ("Apple", None), ("A หรือ B ดี", None), ("", None), ("D", None), ("a a a", "A"),
])
def test_parse_choice(text, expected):
    assert sf.parse_choice(text) == expected


def comment(author, text, minutes):
    at = sf.now() - timedelta(hours=10) + timedelta(minutes=minutes)
    return {"author": author, "text": text, "published_at": at.isoformat()}


def test_tally_one_vote_per_author_latest_wins():
    comments = [comment("u1", "A", 0), comment("u1", "B", 5), comment("u2", "B", 1)]
    r = sf.tally(comments, closes_at=None, min_votes=1)
    assert r["counts"] == {"A": 0, "B": 2, "C": 0} and r["winner"] == "B"


def test_tally_ignores_late_and_invalid_comments():
    closes = sf.now() - timedelta(hours=10) + timedelta(minutes=3)
    comments = [comment("u1", "A", 0), comment("u2", "B", 10), comment("u3", "nice video", 1), comment("", "C", 1)]
    r = sf.tally(comments, closes_at=closes, min_votes=1)
    assert r["total"] == 1 and r["winner"] == "A"


def test_tally_needs_minimum_votes():
    r = sf.tally([comment("u1", "A", 0)], closes_at=None, min_votes=2)
    assert r["total"] == 1 and r["winner"] is None


def test_tally_tie_goes_to_choice_that_reached_count_first():
    comments = [comment("u1", "B", 0), comment("u2", "A", 1), comment("u3", "B", 2), comment("u4", "A", 3)]
    assert sf.tally(comments, closes_at=None, min_votes=1)["winner"] == "B"


# ---------------------------------------------------------------- validation

def test_valid_draft():
    assert sf.validate_episode(make_episode(), 1) == []


def test_episode_rules():
    errs = sf.validate_episode(make_episode(number=2, scenes=[], choices=[{"label": "A", "text": "x"}]), 1)
    assert any("file name" in e for e in errs)
    assert any("3-14 scenes" in e for e in errs)
    assert any("A, B, C" in e for e in errs)


def test_duration_limits():
    short = make_episode(scenes=[{"narration": "n", "visual_prompt": "v", "duration_seconds": 3}] * 4)
    assert any("total duration" in e for e in sf.validate_episode(short))
    bad = make_episode()
    bad["scenes"][0]["duration_seconds"] = 20
    assert any("2-12" in e for e in sf.validate_episode(bad))


def test_duplicate_choices_rejected():
    ep = make_episode(choices=[{"label": l, "text": "same"} for l in "ABC"])
    assert any("different" in e for e in sf.validate_episode(ep))


def test_approved_needs_passing_quality():
    assert sf.validate_episode(make_episode(status="approved", quality=GOOD_REVIEW)) == []
    low = json.loads(json.dumps(GOOD_REVIEW))
    low["scores"]["hook"] = 6
    assert sf.validate_episode(make_episode(status="approved", quality=low))
    assert sf.validate_episode(make_episode(status="approved", quality={**GOOD_REVIEW, "approved": False}))
    assert sf.validate_episode(make_episode(status="approved"))


def test_published_needs_video_and_time():
    errs = sf.validate_episode(make_episode(status="published", quality=GOOD_REVIEW))
    assert any("youtube_video_id" in e for e in errs) and any("published_at" in e for e in errs)


# ---------------------------------------------------------------- lifecycle

def add_art(data, slug, number, scenes):
    d = data / slug / "art" / f"ep{number:02d}"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(1, scenes + 1):
        (d / f"scene{i}.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920"/>')


def write_ep(data, slug, ep):
    sf.write_json(data / slug / f"ep{ep['number']:02d}.json", ep)


def test_status_walks_the_lifecycle(data):
    slug = "the-13th-door"
    assert sf.next_action(slug) == "write ep01 (pilot)"
    write_ep(data, slug, make_episode())
    assert sf.next_action(slug).startswith("quality-review")
    write_ep(data, slug, make_episode(quality={**GOOD_REVIEW, "approved": False}))
    assert sf.next_action(slug).startswith("fix")
    write_ep(data, slug, make_episode(status="approved", quality=GOOD_REVIEW))
    assert sf.next_action(slug).startswith("upload")
    assert any("missing art" in e for e in sf.validate_all()[f"{slug}/ep01.json"])
    add_art(data, slug, 1, 8)

    published_at = (sf.now() - timedelta(hours=sf.VOTING_WINDOW_HOURS + 1)).isoformat()
    sf.publish(slug, 1, "vid123", published_at)
    assert sf.next_action(slug).startswith("wait")

    ep = sf.read_json(data / slug / "ep01.json")
    ep["votes"] = {"total": 12, "counts": {"A": 3, "B": 8, "C": 1}, "winner": "B"}
    write_ep(data, slug, ep)
    assert sf.close_due_votes() == [f"votes: {slug} ep01 closed, winner=B"]
    assert sf.load_series(slug)["decisions"][-1]["winner_text"] == "choice B"
    assert sf.next_action(slug) == "write ep02 (audience chose B)"
    assert sf.validate_all() == {}


def test_publish_requires_approved(data):
    write_ep(data, "the-13th-door", make_episode())
    with pytest.raises(sf.StoryForgeError, match="only an approved"):
        sf.publish("the-13th-door", 1, "vid")


def test_missing_episode_is_a_clean_error(data):
    with pytest.raises(sf.StoryForgeError, match="no episode"):
        sf.publish("the-worst-npc", 1, "x")
    assert sf.main(["manifest", "the-worst-npc", "1"]) == 1


def test_close_without_votes_needs_showrunner(data):
    slug = "the-13th-door"
    old = (sf.now() - timedelta(hours=sf.VOTING_WINDOW_HOURS + 1)).isoformat()
    write_ep(data, slug, make_episode(status="published", quality=GOOD_REVIEW, youtube_video_id="v", published_at=old))
    sf.close_due_votes()
    assert sf.next_action(slug).startswith("showrunner")


def test_manifest(data):
    write_ep(data, "the-13th-door", make_episode())
    m = sf.build_manifest("the-13th-door", 1)
    assert m["duration_frames"] == 8 * 10 * sf.FPS + 5 * sf.FPS
    assert m["scenes"][1]["start_frame"] == 10 * sf.FPS
    assert m["characters"][0]["name"] == "ต้น"


# ---------------------------------------------------------------- Windsor.ai

class FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_opener(routes):
    """routes: substring of the fields param -> response rows."""
    def opener(req, timeout=None):
        for key, rows in routes.items():
            if key in req.full_url:
                return FakeResponse(json.dumps({"data": rows}).encode())
        raise AssertionError(req.full_url)
    return opener


def test_windsor_error_hides_key(monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "SECRETKEY")

    def opener(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 401, "x", {}, io.BytesIO(b'{"error": "bad key SECRETKEY"}'))
    with pytest.raises(sf.StoryForgeError) as e:
        sf.windsor_query(["video"], opener=opener)
    assert "SECRETKEY" not in str(e.value) and "***" in str(e.value)


def test_windsor_requires_key(monkeypatch):
    monkeypatch.delenv("WINDSOR_API_KEY", raising=False)
    with pytest.raises(sf.StoryForgeError, match="not set"):
        sf.windsor_query(["video"])


def test_sync_stores_stats_and_votes(data, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    slug = "the-13th-door"
    published = sf.now() - timedelta(hours=5)
    write_ep(data, slug, make_episode(status="published", quality=GOOD_REVIEW,
                                      youtube_video_id="vid1", published_at=published.isoformat()))
    at = (published + timedelta(minutes=30)).isoformat()
    routes = {
        "comment_text": [
            {"comment_video_id": "vid1", "comment_author": f"u{i}", "comment_text": "เลือก A", "comment_published_at": at}
            for i in range(10)
        ] + [{"comment_video_id": "other", "comment_author": "x", "comment_text": "B", "comment_published_at": at}],
        "average_view_percentage": [
            {"video": "vid1", "views": 100, "average_view_percentage": 50, "likes": 5},
            {"video": "vid1", "views": 300, "average_view_percentage": 70, "likes": 7},
            {"video": "other", "views": 999},
        ],
    }
    sf.sync(opener=fake_opener(routes))
    ep = sf.read_json(data / slug / "ep01.json")
    assert ep["stats"]["views"] == 400 and ep["stats"]["likes"] == 12
    assert ep["stats"]["average_view_percentage"] == 65.0
    assert ep["votes"]["winner"] == "A" and ep["votes"]["total"] == 10


def test_sync_without_published_episodes_makes_no_request(data):
    assert sf.sync(opener=lambda *a, **k: pytest.fail("should not call Windsor")) == [f"sync: no episodes published in the last {sf.SYNC_DAYS} days"]


def test_sync_skips_old_episodes(data):
    old = (sf.now() - timedelta(days=sf.SYNC_DAYS + 1)).isoformat()
    write_ep(data, "the-13th-door", make_episode(status="closed", quality=GOOD_REVIEW, youtube_video_id="v", published_at=old))
    assert sf.sync(opener=lambda *a, **k: pytest.fail("should not call Windsor"))[0].startswith("sync: no episodes")


# ---------------------------------------------------------------- video + upload

def test_render_needs_art(data):
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW))
    with pytest.raises(sf.StoryForgeError, match="missing art: scene1.svg"):
        sf.render("the-13th-door", 1)


def test_next_upload_slot_skips_taken_and_too_soon(data, monkeypatch):
    monkeypatch.setattr(sf, "UPLOAD_SLOTS", ["18:00"])
    at = sf.datetime(2026, 12, 2, 17, 30, tzinfo=sf.BANGKOK)  # less than an hour before today's slot
    assert sf.next_upload_slot(at) == sf.datetime(2026, 12, 3, 18, 0, tzinfo=sf.BANGKOK)
    taken = sf.datetime(2026, 12, 3, 18, 0, tzinfo=sf.BANGKOK).isoformat()
    write_ep(data, "the-13th-door", make_episode(status="published", quality=GOOD_REVIEW, youtube_video_id="v", published_at=taken))
    assert sf.next_upload_slot(at) == sf.datetime(2026, 12, 4, 18, 0, tzinfo=sf.BANGKOK)


def test_upload_info(data):
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, title="ประตูบานที่ 13"))
    info = sf.upload_info("the-13th-door", 1, at=sf.datetime(2027, 1, 10, 9, 0, tzinfo=sf.BANGKOK))
    assert info["title"] == "THE 13TH DOOR EP.01 | ประตูบานที่ 13"
    assert info["made_for_kids"] is False and info["privacy_status"] == "private"
    assert info["publish_at"] == "2027-01-10T16:00:00+07:00"  # first default slot
    assert "A – choice A" in info["description"] and "#Shorts" in info["description"]


def test_upload_info_requires_approved(data):
    write_ep(data, "the-13th-door", make_episode())
    with pytest.raises(sf.StoryForgeError, match="only an approved"):
        sf.upload_info("the-13th-door", 1)


def test_stage_video_builds_raw_url(data, tmp_path, monkeypatch):
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    with pytest.raises(sf.StoryForgeError, match="no video"):
        sf.stage_video("the-13th-door", 1, push=False)
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"fake mp4")
    url = sf.stage_video("the-13th-door", 1, push=False)
    assert url.startswith("https://raw.githubusercontent.com/owner/repo/")
    assert url.endswith("/the-13th-door-ep01.mp4") and len(url.split("/")[5]) == 40


@pytest.mark.parametrize("remote,expected", [
    ("https://github.com/Harmonizy/harmonie-storyforge.git", "Harmonizy/harmonie-storyforge"),
    ("git@github.com:Harmonizy/harmonie-storyforge.git", "Harmonizy/harmonie-storyforge"),
    ("http://proxy@127.0.0.1:1234/git/Harmonizy/harmonie-storyforge", "Harmonizy/harmonie-storyforge"),
])
def test_github_repo_from_remote(monkeypatch, remote, expected):
    monkeypatch.delenv("STORYFORGE_GITHUB_REPO", raising=False)
    monkeypatch.setattr(sf, "_git", lambda *a, **k: remote)
    assert sf.github_repo() == expected


def test_sync_skips_episodes_not_yet_released(data):
    future = (sf.now() + timedelta(hours=3)).isoformat()
    write_ep(data, "the-13th-door", make_episode(status="published", quality=GOOD_REVIEW, youtube_video_id="v", published_at=future))
    assert sf.sync(opener=lambda *a, **k: pytest.fail("should not call Windsor"))[0].startswith("sync: no episodes")


def test_upload_end_to_end(data, tmp_path, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    monkeypatch.setattr(sf, "DAILY_MIN_UPLOADS", 0)  # always a scheduled slot, whatever the time of day
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"fake mp4")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    add_art(data, "the-13th-door", 1, 8)
    sent = {}

    def opener(req, timeout=None):
        sent["method"], sent["url"], sent["body"] = req.get_method(), req.full_url, json.loads(req.data)
        return FakeResponse(json.dumps({"result": "Uploaded", "data": {"video_id": "abcdefghijk"}}).encode())

    msg = sf.upload("the-13th-door", 1, opener=opener, push=False)
    assert sent["method"] == "POST" and "/youtube/actions?" in sent["url"]
    assert sent["body"]["action"] == "upload_video" and sent["body"]["account"] == sf.YOUTUBE_ACCOUNT
    assert sent["body"]["params"]["video_url"].startswith("https://raw.githubusercontent.com/owner/repo/")
    ep = sf.read_json(data / "the-13th-door" / "ep01.json")
    assert ep["status"] == "published" and ep["youtube_video_id"] == "abcdefghijk"
    assert ep["published_at"] == sent["body"]["params"]["publish_at"]
    assert "watch?v=abcdefghijk" in msg


def test_upload_without_video_id_keeps_episode_approved(data, tmp_path, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"x")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    with pytest.raises(sf.StoryForgeError, match="no video id"):
        sf.upload("the-13th-door", 1, opener=lambda req, timeout=None: FakeResponse(b'{"result": "?"}'), push=False)
    assert sf.read_json(data / "the-13th-door" / "ep01.json")["status"] == "approved"


@pytest.mark.parametrize("result,expected", [
    ({"data": {"video_id": "b5LDvwYFfeY"}}, "b5LDvwYFfeY"),
    ({"result": "Uploaded. URL: https://www.youtube.com/watch?v=b5LDvwYFfeY."}, "b5LDvwYFfeY"),
    ({"result": "nothing"}, None),
])
def test_find_video_id(result, expected):
    assert sf._find_key(result, "video_id") == expected


# ---------------------------------------------------------------- voice clips, long-form

def test_saved_voice_matches_narration_and_voice(data, tmp_path):
    raw = tmp_path / "raw.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", str(raw)], check=True)
    clip = sf.save_voice("project-eden", 1, 2, "บรรยาย", "Kore", raw)
    assert clip.suffix == ".m4a" and clip.exists()
    assert sf.saved_voice("project-eden", 1, 2, "บรรยาย", "Kore") == clip
    assert sf.saved_voice("project-eden", 1, 2, "บรรยายใหม่", "Kore") is None  # narration edited: redo
    assert sf.saved_voice("project-eden", 1, 2, "บรรยาย", "Puck") is None
    assert sf.saved_voice("project-eden", 1, 3, "บรรยาย", "Kore") is None


def released(n, days_ago):
    at = (sf.now() - timedelta(days=days_ago)).isoformat()
    return make_episode(number=n, status="closed", quality=GOOD_REVIEW, youtube_video_id=f"v{n}", published_at=at)


def test_compile_due_rules(data):
    slug = "the-13th-door"
    for n in (1, 2):
        write_ep(data, slug, released(n, 10 - n))
    assert sf.compile_due(slug) == []                      # fewer than 3 released
    write_ep(data, slug, released(3, 5))
    assert sf.compile_due(slug) == [1, 2, 3]
    s = sf.load_series(slug)
    s["compilations"] = [{"episodes": [1, 2, 3], "video_id": "L1", "published_at": (sf.now() - timedelta(days=2)).isoformat()}]
    sf.save_series(s)
    assert sf.compile_due(slug) == []                      # nothing new
    write_ep(data, slug, released(4, 1))
    assert sf.compile_due(slug) == []                      # last compilation only 2 days ago
    s["status"] = "completed"
    sf.save_series(s)
    assert sf.compile_due(slug) == [1, 2, 3, 4]            # story ended: compile now


def test_compilation_cards_show_audience_choice(data):
    slug = "the-13th-door"
    for n in (1, 2):
        write_ep(data, slug, released(n, 3))
    s = sf.load_series(slug)
    s["decisions"] = [{"episode": 1, "winner": "B", "winner_text": "ทำลายประตู", "counts": {"A": 3, "B": 9, "C": 1}}]
    sf.save_series(s)
    cards = sf.compilation_cards(slug, [1, 2])
    assert cards[0]["title"] == "THE 13TH DOOR" and cards[1]["kicker"] == "ตอนที่ 1"
    assert cards[2]["subtitle"] == "ผู้ชมเลือก B: ทำลายประตู (13 โหวต)"
    assert "Shorts" in cards[-1]["subtitle"]


@pytest.mark.parametrize("secs,expected", [(0, "0:00"), (65.4, "1:05"), (3725, "1:02:05")])
def test_chapter_time(secs, expected):
    assert sf._chapter_time(secs) == expected


def test_analyze_episode_stores_lesson(data, monkeypatch):
    import insights
    write_ep(data, "the-13th-door", released(1, 2))
    monkeypatch.setattr(sf, "RESEARCH_DIR", data.parent / "research")
    monkeypatch.setattr(insights, "analyze_video", lambda url, stats=None, opener=None: {
        "url": url, "model": "m", "analysis": "ดี\nLESSON: เปิดเรื่องให้เร็วขึ้น", "lesson": "เปิดเรื่องให้เร็วขึ้น"})
    out = sf.analyze_episode("the-13th-door", 1)
    assert "LESSON: เปิดเรื่องให้เร็วขึ้น" in out
    assert sf.load_episode("the-13th-door", 1)["analysis"]["lesson"] == "เปิดเรื่องให้เร็วขึ้น"


# ---------------------------------------------------------------- free-AI drafting

def test_draft_episode_builds_valid_draft(data, monkeypatch):
    import llm
    reply = {"title": "ประตู", "scenes": [{"narration": f"ฉาก {i}", "visual_prompt": "door", "duration_seconds": 6}
                                         for i in range(7)],
             "choices": [{"label": l, "text": f"ทาง {l}"} for l in "abc"], "character_deaths": []}

    def fake_generate(task, system, prompt, json_mode=False, validate=None, opener=None):
        assert task == "write" and "pilot" in prompt and "THE 13TH DOOR" in prompt
        assert validate(reply) == []          # 42 s is scaled into range, labels upper-cased
        return reply, "groq/q1"
    monkeypatch.setattr(llm, "generate", fake_generate)
    out = sf.draft_episode("the-13th-door")
    ep = sf.load_episode("the-13th-door", 1)
    assert "drafted by groq/q1" in out and ep["drafted_by"] == "groq/q1" and ep["status"] == "draft"
    assert 60 <= sum(s["duration_seconds"] for s in ep["scenes"]) <= 120
    assert [c["label"] for c in ep["choices"]] == ["A", "B", "C"]
    assert sf.validate_episode(ep, 1) == []


def test_draft_refuses_when_not_needed(data):
    write_ep(data, "the-13th-door", make_episode())
    with pytest.raises(sf.StoryForgeError, match="does not need"):
        sf.draft_episode("the-13th-door")


def test_draft_prompt_follows_the_vote(data):
    write_ep(data, "the-13th-door", released(1, 3))
    s = sf.load_series("the-13th-door")
    s["decisions"] = [{"episode": 1, "winner": "C", "winner_text": "พูดตอบกลับ", "counts": {}}]
    sf.save_series(s)
    prompt, number, continues = sf.draft_prompt("the-13th-door")
    assert number == 2 and continues == {"episode": 1, "label": "C", "text": "พูดตอบกลับ"}
    assert "The audience chose C" in prompt and "Previous episode 1" in prompt


def test_upload_now_is_public_immediately(data, tmp_path, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"x")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    sent = {}

    def opener(req, timeout=None):
        sent.update(json.loads(req.data)["params"])
        return FakeResponse(json.dumps({"data": {"video_id": "abcdefghijk"}}).encode())
    msg = sf.upload("the-13th-door", 1, opener=opener, push=False, now_=True)
    assert sent["privacy_status"] == "public" and "publish_at" not in sent and "public now" in msg
    ep = sf.load_episode("the-13th-door", 1)
    assert ep["status"] == "published" and sf.parse_ts(ep["published_at"]) <= sf.now()


def test_publish_fixes_voting_close_time(data):
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    sf.publish("the-13th-door", 1, "v", "2026-12-04T07:00:00+07:00")
    ep = sf.load_episode("the-13th-door", 1)
    assert sf.parse_ts(ep["voting_closes_at"]) == sf.parse_ts("2026-12-04T07:00:00+07:00") + timedelta(hours=sf.VOTING_WINDOW_HOURS)
    ep["voting_closes_at"] = "2026-12-06T07:00:00+07:00"  # an older promise is kept
    assert sf.voting_closes_at(ep) == sf.parse_ts("2026-12-06T07:00:00+07:00")


def test_upload_releases_now_when_today_is_short(data, tmp_path, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"x")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    late = sf.datetime.now(sf.BANGKOK).replace(hour=23, minute=0, second=0, microsecond=0)
    monkeypatch.setattr(sf, "now", lambda: late.astimezone(sf.timezone.utc))
    sent = {}

    def opener(req, timeout=None):
        sent.update(json.loads(req.data)["params"])
        return FakeResponse(json.dumps({"data": {"video_id": "abcdefghijk"}}).encode())
    msg = sf.upload("the-13th-door", 1, opener=opener, push=False)
    assert sent["privacy_status"] == "public" and "publish_at" not in sent and "public now" in msg


def test_upload_retries_youtube_rate_limit(data, tmp_path, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    monkeypatch.setenv("STORYFORGE_GITHUB_REPO", "owner/repo")
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setattr(sf, "UPLOAD_RATE_LIMIT_WAITS", (0, 0))
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"x")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    calls = []

    def opener(req, timeout=None):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 400, "x", {}, io.BytesIO(
                b'{"error": "YouTube rate-limited the upload. Wait a minute and run the action again."}'))
        return FakeResponse(json.dumps({"data": {"video_id": "abcdefghijk"}}).encode())
    sf.upload("the-13th-door", 1, opener=opener, push=False)
    assert len(calls) == 2 and sf.load_episode("the-13th-door", 1)["status"] == "published"


# ---------------------------------------------------------------- camera moves and audience insights

def test_camera_must_be_known():
    ep = make_episode()
    ep["scenes"][0]["camera"] = "left"
    assert sf.validate_episode(ep) == []
    ep["scenes"][1]["camera"] = "spin"
    assert any("camera" in e for e in sf.validate_episode(ep))


def test_scene_at():
    assert sf._scene_at([0, 10, 20], 0) == 1
    assert sf._scene_at([0, 10, 20], 15) == 2
    assert sf._scene_at([0, 10, 20], 99) == 3


def test_retention_due_after_two_days_and_again_after_a_week():
    at = datetime(2027, 1, 20, tzinfo=timezone.utc)
    ep = {"published_at": (at - timedelta(hours=10)).isoformat()}
    assert not sf._retention_due(ep, at)
    ep = {"published_at": (at - timedelta(days=3)).isoformat()}
    assert sf._retention_due(ep, at)
    ep["retention"] = {"fetched_at": (at - timedelta(days=1)).isoformat()}
    assert not sf._retention_due(ep, at)
    ep = {"published_at": (at - timedelta(days=8)).isoformat(),
          "retention": {"fetched_at": (at - timedelta(days=6)).isoformat()}}
    assert sf._retention_due(ep, at)


def test_fetch_retention_maps_drops_to_scenes(data, monkeypatch):
    monkeypatch.setenv("WINDSOR_API_KEY", "k")
    ep = make_episode(status="published", quality=GOOD_REVIEW, youtube_video_id="abcdefghijk",
                      published_at="2027-01-01T10:00:00+00:00")
    write_ep(data, "the-13th-door", ep)
    # 8 scenes x 10 s + 5 s end card = 85 s; viewers fall hardest around 42.5 s (scene 5)
    rows = [{"elapsed_video_time_ratio": x, "audience_watch_ratio": w, "relative_retention_performance": 0.6}
            for x, w in ((0.0, 1.0), (0.25, 0.9), (0.5, 0.5), (0.75, 0.45), (1.0, 0.4))]
    seen = {}

    def opener(req, timeout=None):
        seen["url"] = req.full_url
        return FakeResponse(json.dumps({"data": rows}).encode())
    rt = sf.fetch_retention("the-13th-door", 1, opener=opener)
    assert "abcdefghijk" in urllib.parse.unquote(seen["url"])
    assert rt["biggest_drops"][0]["scene"] == 5
    assert rt["hold_end"] == 0.4 and rt["relative"] == 0.6
    assert sf.load_episode("the-13th-door", 1)["retention"]["hold_3s"] == 1.0


def test_standalone_episode_rules():
    ep = make_episode(standalone=True, choices=[], question="ถ้าเป็นคุณ จะทำยังไง")
    assert sf.validate_episode(ep) == []
    assert sf.validate_episode(make_episode(standalone=True, choices=[])) == []  # question is optional
    assert any("no choices" in e for e in sf.validate_episode(make_episode(standalone=True, question="q")))


def test_scene_speaker_and_sfx_are_checked():
    ep = make_episode()
    ep["scenes"][0].update(speaker="แม่", sfx="pop")
    assert sf.validate_episode(ep) == []
    ep["scenes"][1]["sfx"] = "explosion"
    ep["scenes"][2]["speaker"] = ""
    errs = sf.validate_episode(ep)
    assert any("sfx" in e for e in errs) and any("speaker" in e for e in errs)


def test_standalone_publishes_without_a_vote(data):
    slug = "the-13th-door"
    write_ep(data, slug, make_episode(status="approved", quality=GOOD_REVIEW, standalone=True, choices=[],
                                      question="คุณว่าไง"))
    add_art(data, slug, 1, 8)
    assert "no vote" in sf.publish(slug, 1, "vid1")
    ep = sf.read_json(data / slug / "ep01.json")
    assert "voting_closes_at" not in ep and sf.voting_closes_at(ep) is None
    assert sf.close_due_votes(sf.now() + timedelta(days=3)) == []
    assert sf.next_action(slug) == "write ep02 (standalone, no vote to wait for)"


def test_manifest_carries_speaker_sfx_and_talk(data):
    slug = "the-13th-door"
    ep = make_episode(standalone=True, choices=[], question="q?")
    ep["scenes"][1].update(speaker="แม่", sfx="boing")
    write_ep(data, slug, ep)
    m = sf.build_manifest(slug, 1)
    assert m["standalone"] and m["question"] == "q?" and m["choices"] == []
    assert m["scenes"][0]["talk"] is True and "speaker" not in m["scenes"][0]
    assert m["scenes"][1]["talk"] is False and m["scenes"][1]["speaker"] == "แม่" and m["scenes"][1]["sfx"] == "boing"


def test_gate_needs_eight_but_released_episodes_keep_their_old_pass():
    assert any("quality" in e for e in sf.validate_episode(make_episode(status="approved", quality=OLD_REVIEW)))
    assert sf.validate_episode(make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL)) == []
    released = make_episode(status="published", quality=OLD_REVIEW, youtube_video_id="v", published_at="2026-12-01T10:00:00+07:00")
    assert sf.validate_episode(released) == []


def test_upload_refuses_without_visual_review(data, tmp_path, monkeypatch):
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"fake mp4")
    weak = {"approved": True, "scores": {**GOOD_VISUAL["scores"], "motion": 6}, "issues": ["static"]}
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=weak))
    with pytest.raises(sf.StoryForgeError, match="visual review"):
        sf.upload("the-13th-door", 1, push=False)
    assert sf.load_episode("the-13th-door", 1)["status"] == "approved"


def test_visual_gate_average_rule():
    ok = {"scores": {"readability": 8, "staging": 7, "color": 8, "character": 7, "motion": 8}}
    assert sf.visual_passes(ok)
    low = {"scores": {**ok["scores"], "motion": 6, "color": 10}}
    assert not sf.visual_passes(low)
    avg = {"scores": {"readability": 7, "staging": 7, "color": 7, "character": 7, "motion": 7}}
    assert sf.visual_passes(avg)  # owner 2026-12-10: average 7.0 is enough
    assert not sf.visual_passes(None)


def test_upload_uses_youtube_api_when_configured(data, tmp_path, monkeypatch):
    import io, json as _json
    monkeypatch.setattr(sf, "MEDIA_DIR", tmp_path / "media")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "the-13th-door-ep01.mp4").write_bytes(b"fake mp4")
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
        monkeypatch.setenv(k, "x")
    write_ep(data, "the-13th-door", make_episode(status="approved", quality=GOOD_REVIEW, visual_quality=GOOD_VISUAL))
    calls = []

    class Resp(io.BytesIO):
        def __init__(self, body, headers=None):
            super().__init__(body); self.headers = headers or {}
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def opener(req, timeout=None):
        calls.append((req.get_method(), req.full_url))
        if "oauth2" in req.full_url:
            return Resp(b'{"access_token": "t"}')
        if req.get_method() == "POST":
            meta = _json.loads(req.data)
            assert meta["status"]["selfDeclaredMadeForKids"] is False
            return Resp(b"", {"Location": "https://upload.example/x"})
        return Resp(b'{"id": "VID123"}')
    out = sf.upload("the-13th-door", 1, opener=opener, push=False)
    assert "VID123" in out and [m for m, _ in calls] == ["POST", "POST", "PUT"]
    assert sf.load_episode("the-13th-door", 1)["youtube_video_id"] == "VID123"


def test_manifest_carries_pixel_style(data):
    write_ep(data, "the-13th-door", make_episode())
    assert sf.build_manifest("the-13th-door", 1)["pixel"] == 0  # smooth unless the series asks
    f = data / "the-13th-door" / "series.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d.update(pixel=6, accent="neon")
    f.write_text(json.dumps(d), encoding="utf-8")
    m = sf.build_manifest("the-13th-door", 1)
    assert (m["pixel"], m["accent"]) == (6, "neon")


def test_pixel_art_scene_is_valid_svg():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "art"))
    import pixel as px
    bg, light = px.Layer(), px.Layer("fx-flicker", .4)
    px.room(bg, light)
    svg = px.scene(bg, light, px.K(60, px.FLOOR + 20, "happy", "wave", puifai_on=True), px.PF(120, px.FLOOR + 20),
                   px.P(150, px.FLOOR + 20, "mom", talk=True))
    assert svg.startswith("<svg") and 'viewBox="0 0 1080 1920"' in svg
    assert 'class="alta"' in svg and "fx-flicker" in svg and "<text" not in svg


def test_khajee_walk_cycle_has_four_frames():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "art"))
    import pixel as px
    svg = px.scene(px.walk(60, px.FLOOR + 20, puifai_on=True))
    assert all(svg.count(f'class="wf{k}"') == 2 for k in range(4)) and 'class="fx-stroll"' in svg
    assert "__T__" not in svg
