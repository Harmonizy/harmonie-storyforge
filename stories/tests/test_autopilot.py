import sys
from datetime import datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import pytest
import requests
from django.urls import reverse
from django.utils import timezone

from stories.models import AgentRun, AnalyticsSnapshot, Choice, CostLog, Episode, Series, Vote
from stories.services import autopilot, director, quality, showrunner, windsor

S = Series.Status


# --- fakes -----------------------------------------------------------------

def episode_out():
    return director.EpisodeOut(
        title="ตอนใหม่",
        scenes=[director.SceneOut(narration=f"ฉาก {i}", visual_prompt="v", duration_seconds=5) for i in range(5)],
        choices=[director.ChoiceOut(label=c, text=f"ทาง {c}") for c in "ABC"],
        character_updates=[],
    )


def review_out(approved=True, score=8):
    return quality.Review(
        approved=approved,
        scores=quality.Scores(originality=score, consistency=score, hook=score, thai_quality=score),
        issues=[] if approved else ["ซ้ำกับตอนก่อน"],
    )


def plan_out(actions=(), new=0):
    return showrunner.ShowrunnerPlan(
        summary="สรุป", actions=list(actions),
        new_series=[showrunner.NewSeries(
            title=f"New Story {i}", genre="MYSTERY", logline="ปริศนา", world_rules=["r"], tone="t",
            visual_style="v", characters=[showrunner.NewCharacter(name="เอ", personality="p", appearance="a")],
        ) for i in range(new)],
    )


class FakeClaude:
    """Returns a canned object per requested output model and records calls."""

    def __init__(self, review=None, plan=None, usage=(10_000, 5_000)):
        self.outputs = {
            director.EpisodeOut: episode_out(),
            quality.Review: review or review_out(),
            showrunner.ShowrunnerPlan: plan or plan_out(),
        }
        self.usage = usage
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kw):
        self.calls.append(kw["output_format"])
        return SimpleNamespace(stop_reason="end_turn", parsed_output=self.outputs[kw["output_format"]],
                               usage=SimpleNamespace(input_tokens=self.usage[0], output_tokens=self.usage[1]))


class FakeResponse:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.requests.append((url, params))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def series(db):
    return Series.objects.create(title="Door", slug="door", genre="HORROR", logline="x")


def published(series, video_id="vid1", number=1, ago=timedelta(hours=1)):
    ep = Episode.objects.create(series=series, number=number, title="t", status=Episode.Status.PUBLISHED,
                                published_at=timezone.now() - ago, youtube_video_id=video_id,
                                voting_closes_at=timezone.now() + timedelta(hours=40))
    for c in "ABC":
        Choice.objects.create(episode=ep, label=c, text=c)
    return ep


# --- windsor ---------------------------------------------------------------

def test_windsor_query_sends_key_as_query_param(settings):
    settings.WINDSOR_API_KEY = "k123"
    settings.WINDSOR_YOUTUBE_ACCOUNT = "UCabc"
    s = FakeSession(FakeResponse(200, {"data": [{"video": "v", "views": 3}]}))
    rows = windsor.query("youtube", ["video", "views"], date_preset="last_7d", session=s)
    url, params = s.requests[0]
    assert url == "https://connectors.windsor.ai/youtube"
    assert params == {"api_key": "k123", "fields": "video,views", "date_preset": "last_7d", "select_accounts": "UCabc"}
    assert rows == [{"video": "v", "views": 3}]


def test_windsor_errors_never_leak_the_key(settings):
    settings.WINDSOR_API_KEY = "secret-key"
    s = FakeSession(
        FakeResponse(401, {"error": {"code": "authentication_error", "message": "Invalid API key provided"}}),
        requests.ConnectionError("https://connectors.windsor.ai/youtube?api_key=secret-key failed"),
    )
    with pytest.raises(windsor.WindsorError, match="Invalid API key") as e1:
        windsor.query("youtube", ["views"], session=s)
    with pytest.raises(windsor.WindsorError) as e2:
        windsor.query("youtube", ["views"], session=s)
    assert "secret-key" not in str(e1.value) + str(e2.value)


def test_windsor_redacts_key_echoed_in_error(settings):
    # Real response shape seen from connectors.windsor.ai with a bad key.
    settings.WINDSOR_API_KEY = "bad-key-123"
    s = FakeSession(FakeResponse(400, {"error": "Please check the API key used: bad-key-123", "code": "user_error"}))
    with pytest.raises(windsor.WindsorError) as e:
        windsor.query("youtube", ["views"], session=s)
    assert "bad-key-123" not in str(e.value) and "***" in str(e.value)


def test_windsor_unconfigured(settings):
    settings.WINDSOR_API_KEY = ""
    with pytest.raises(windsor.WindsorError):
        windsor.query("youtube", ["views"])


def test_sync_video_stats_aggregates_days(series, settings):
    settings.WINDSOR_API_KEY = "k"
    ep = published(series, "vid1", ago=timedelta(days=2))
    rows = [
        {"date": "d1", "video": "vid1", "views": 100, "estimated_minutes_watched": 50, "average_view_duration": 30,
         "average_view_percentage": 60, "likes": 5, "comments": 2, "shares": 1, "subscribers_gained": 1},
        {"date": "d2", "video": "vid1", "views": 300, "estimated_minutes_watched": 90, "average_view_duration": 20,
         "average_view_percentage": 40, "likes": 10, "comments": 3, "shares": 0, "subscribers_gained": 2},
        {"date": "d2", "video": "someone-else", "views": 999},
    ]
    windsor.sync_video_stats(session=FakeSession(FakeResponse(200, {"data": rows})))
    snap = AnalyticsSnapshot.objects.get(episode=ep)
    assert snap.views == 400 and snap.likes == 15 and snap.subscribers_gained == 3
    assert snap.average_view_percentage == pytest.approx(45)  # (60*100 + 40*300) / 400
    ep.refresh_from_db()
    assert ep.views == 400


def test_comment_votes_from_windsor(series, settings):
    settings.WINDSOR_API_KEY = "k"
    ep = published(series, "vid1")
    now = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = [
        {"comment_video_id": "vid1", "comment_author": "Nok", "comment_text": "เลือก B", "comment_published_at": now},
        {"comment_video_id": "vid1", "comment_author": "Ton", "comment_text": "สนุก", "comment_published_at": now},
        {"comment_video_id": "vid1", "comment_author": "Ploy", "comment_text": "C", "comment_published_at": now},
        {"comment_video_id": "other", "comment_author": "X", "comment_text": "A", "comment_published_at": now},
    ]
    windsor.import_comment_votes(session=FakeSession(FakeResponse(200, {"data": rows})))
    assert sorted(ep.votes.values_list("voter_id", flat=True)) == ["yt-name:Nok", "yt-name:Ploy"]


# --- showrunner ------------------------------------------------------------

def test_showrunner_applies_actions_learnings_and_caps_new_series(series, settings):
    settings.MAX_ACTIVE_SERIES = 2
    settings.NEW_SERIES_PER_RUN = 5
    Series.objects.filter(pk=series.pk).update(status=S.ACTIVE)
    weak = Series.objects.create(title="Weak", slug="weak", genre="HORROR", logline="x", status=S.ACTIVE)
    plan = plan_out(actions=[
        showrunner.SeriesAction(slug="door", action="continue", reason="good", learning="เปิดเรื่องด้วยเสียงก่อนภาพ"),
        showrunner.SeriesAction(slug="weak", action="pause", reason="low retention", learning=""),
        showrunner.SeriesAction(slug="ghost", action="pause", reason="?", learning=""),  # unknown slug ignored
    ], new=3)
    showrunner.apply_plan(plan)
    series.refresh_from_db()
    weak.refresh_from_db()
    assert series.story_bible["learnings"] == ["เปิดเรื่องด้วยเสียงก่อนภาพ"]
    assert weak.status == S.DORMANT
    # 1 live series left, cap is 2 -> only one new series created even though 3 were proposed
    assert Series.objects.filter(story_bible__created_by="showrunner").count() == 1


def test_showrunner_does_not_pause_during_open_vote(series):
    Series.objects.filter(pk=series.pk).update(status=S.VOTING)
    published(series)
    lines = showrunner.apply_plan(plan_out(actions=[
        showrunner.SeriesAction(slug="door", action="pause", reason="r", learning="")]))
    series.refresh_from_db()
    assert series.status == S.VOTING and "postponed" in lines[0]


def test_director_prompt_includes_learnings(series):
    from stories.services.prompts import build_next_episode_prompt
    series.story_bible = {"learnings": ["ตอนจบต้องค้างกว่านี้"]}
    series.save()
    assert "ตอนจบต้องค้างกว่านี้" in build_next_episode_prompt(series)


# --- quality gate ----------------------------------------------------------

@pytest.mark.parametrize("review,expected", [
    (review_out(True, 8), Episode.Status.APPROVED),
    (review_out(True, 5), Episode.Status.DRAFT),    # approved but a score below threshold
    (review_out(False, 9), Episode.Status.DRAFT),
])
def test_quality_gate(series, settings, review, expected):
    settings.QUALITY_MIN_SCORE = 7
    ep = director.generate_next_episode(series, client=FakeClaude())
    quality.review_and_maybe_approve(ep, client=FakeClaude(review=review))
    ep.refresh_from_db()
    assert ep.status == expected
    assert ep.quality_review["scores"]["hook"] == review.scores.hook


# --- autopilot -------------------------------------------------------------

def test_kill_switch(db, settings):
    settings.AUTOPILOT_ENABLED = False
    fake = FakeClaude()
    run = autopilot.run(client=fake)
    assert "disabled" in run.summary and fake.calls == []


def test_assist_mode_reviews_but_never_approves(series, settings):
    settings.AUTONOMY = "assist"
    settings.WINDSOR_API_KEY = ""
    run = autopilot.run(client=FakeClaude())
    ep = series.episodes.get()
    assert ep.status == Episode.Status.DRAFT and ep.quality_review["approved"]
    assert run.ok and "waiting for a human" in run.summary


def test_full_mode_approves_and_reports_missing_render(series, settings):
    settings.AUTONOMY = "full"
    settings.WINDSOR_API_KEY = ""
    settings.RENDER_COMMAND = ""
    run = autopilot.run(client=FakeClaude())
    assert series.episodes.get().status == Episode.Status.APPROVED
    assert "RENDER_COMMAND is not set" in run.summary
    assert AgentRun.objects.count() == 1


def test_full_mode_renders_and_uploads_into_next_slot(series, settings, tmp_path):
    settings.AUTONOMY = "full"
    settings.WINDSOR_API_KEY = ""
    settings.MEDIA_ROOT = str(tmp_path)
    # A stand-in for Remotion: copies the manifest to the output path.
    settings.RENDER_COMMAND = f'{sys.executable} -c "import shutil,sys; shutil.copy(sys.argv[1], sys.argv[2])" {{manifest}} {{output}}'
    with mock.patch("stories.services.youtube.upload_episode", return_value="vidX") as up:
        run = autopilot.run(client=FakeClaude())
    ep = series.episodes.get()
    assert ep.video_file.endswith("door-ep01.mp4")
    path, kwargs = up.call_args.args[1], up.call_args.kwargs
    assert path == ep.video_file and timezone.localtime(kwargs["publish_at"]).time() in autopilot.SLOT_TIMES
    assert "uploaded (vidX)" in run.summary


def test_daily_cost_limit_stops_ai_steps(series, settings):
    settings.DAILY_COST_LIMIT_THB = 10
    settings.WINDSOR_API_KEY = ""
    CostLog.objects.create(provider="claude:director", amount_thb=Decimal("10"))
    fake = FakeClaude()
    run = autopilot.run(client=fake)
    assert fake.calls == [] and "cost limit" in run.summary


def test_one_failing_step_does_not_stop_the_others(series, settings):
    settings.WINDSOR_API_KEY = ""
    with mock.patch("stories.services.showrunner.review_channel", side_effect=RuntimeError("boom")):
        run = autopilot.run(client=FakeClaude())
    assert not run.ok and "showrunner: FAILED" in run.summary
    assert series.episodes.exists()  # director still ran


def test_next_free_slot_skips_taken_and_too_soon(db, series):
    tz = timezone.get_current_timezone()
    now = timezone.make_aware(datetime(2026, 12, 1, 11, 45), tz)
    assert timezone.localtime(autopilot.next_free_slot(now)).time() == time(18, 0)  # 12:00 is <30 min away
    Episode.objects.create(series=series, number=9, title="t",
                           published_at=timezone.make_aware(datetime(2026, 12, 1, 18, 0), tz))
    assert timezone.localtime(autopilot.next_free_slot(now)).time() == time(21, 0)


def test_scheduled_episode_hidden_until_live(client, series):
    ep = published(series, ago=-timedelta(hours=3))  # goes live in 3 hours
    ep.title = "ยังไม่ถึงเวลา"
    ep.save()
    assert "ยังไม่ถึงเวลา" not in client.get(reverse("series_detail", args=[series.slug])).content.decode()
    client.post(reverse("vote", args=[ep.pk]), {"choice": "A"})
    assert Vote.objects.count() == 0


def test_collect_feedback_with_windsor(series, settings):
    settings.WINDSOR_API_KEY = "k"
    settings.COMMENT_VOTES = "windsor"
    published(series, "vid1")
    with mock.patch.object(windsor, "sync_video_stats", return_value=["s"]) as s, \
         mock.patch.object(windsor, "import_comment_votes", return_value=["c"]) as c:
        assert autopilot.collect_feedback() == ["s", "c"]
    s.assert_called_once()
    c.assert_called_once()
