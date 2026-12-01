from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from stories.models import Character, Choice, CostLog, Episode, Interest, Series, Vote
from stories.services import automation, director, publishing, render, voting, youtube

S = Series.Status


# --- helpers ---------------------------------------------------------------

def episode_out(title="ประตูบานที่ 13", choices=("A", "B", "C"), dead=()):
    return director.EpisodeOut(
        title=title,
        scenes=[director.SceneOut(narration=f"ฉาก {i}", visual_prompt=f"dark hallway {i}", duration_seconds=6)
                for i in range(6)],
        choices=[director.ChoiceOut(label=c, text=f"ตัวเลือก {c}") for c in choices],
        character_updates=list(dead),
    )


class FakeClaude:
    def __init__(self, out=None, stop_reason="end_turn"):
        self.calls = []
        self.out = out if out is not None else episode_out()
        self.stop_reason = stop_reason
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            parsed_output=self.out if self.stop_reason == "end_turn" else None,
            usage=SimpleNamespace(input_tokens=10_000, output_tokens=5_000),
        )


@pytest.fixture
def series(db):
    return Series.objects.create(title="THE 13TH DOOR", slug="13th-door", genre="HORROR",
                                 logline="Doors appear at midnight.")


def make_published(series, number=1, closes_in=timedelta(hours=48)):
    ep = Episode.objects.create(series=series, number=number, title=f"ep{number}",
                                status=Episode.Status.PUBLISHED, published_at=timezone.now(),
                                voting_closes_at=timezone.now() + closes_in)
    for label in "ABC":
        Choice.objects.create(episode=ep, label=label, text=f"choice {label}")
    return ep


def cast(ep, label, n, start=0):
    for i in range(start, start + n):
        voting.record_vote(ep, f"v{i}", label, Vote.Source.WEBSITE)


# --- director --------------------------------------------------------------

def test_generate_pilot_creates_draft_with_scenes_choices_and_cost(series, settings):
    settings.USD_TO_THB = 36
    fake = FakeClaude()
    ep = director.generate_next_episode(series, client=fake)

    assert ep.number == 1 and ep.status == Episode.Status.DRAFT
    assert ep.scenes.count() == 6
    assert list(ep.choices.values_list("label", flat=True)) == ["A", "B", "C"]
    # 10k in * $4/M + 5k out * $20/M = $0.14 -> ฿5.04
    assert CostLog.objects.get(episode=ep).amount_thb == Decimal("5.04")
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["fallbacks"] == "default"
    assert "pilot" in call["messages"][0]["content"]
    series.refresh_from_db()
    assert series.status == S.PILOT  # pilot stays PILOT until published


def test_generate_continuation_links_winning_choice_and_advances_status(series):
    ep1 = make_published(series)
    cast(ep1, "B", 12)
    voting.close_voting(ep1)
    Series.objects.filter(pk=series.pk).update(status=S.PRODUCING)
    series.refresh_from_db()
    Character.objects.create(series=series, name="นิด")

    ep2 = director.generate_next_episode(series, client=FakeClaude(out=episode_out(dead=["นิด"])))

    assert ep2.number == 2
    assert ep2.continues_from.label == "B"
    assert not series.characters.get(name="นิด").is_alive
    series.refresh_from_db()
    assert series.status == S.ACTIVE


def test_generate_rejects_bad_choices(series):
    with pytest.raises(director.GenerationError):
        director.generate_next_episode(series, client=FakeClaude(out=episode_out(choices=("A", "B"))))
    assert not series.episodes.exists()


def test_generate_handles_refusal(series):
    with pytest.raises(director.GenerationError, match="declined"):
        director.generate_next_episode(series, client=FakeClaude(stop_reason="refusal"))


# --- publishing ------------------------------------------------------------

def test_approve_then_publish_opens_voting(series, settings):
    settings.VOTING_WINDOW_HOURS = 24
    ep = director.generate_next_episode(series, client=FakeClaude())
    with pytest.raises(publishing.PublishError):
        publishing.mark_published(ep)  # not approved yet
    publishing.approve(ep)
    publishing.mark_published(ep, youtube_video_id="abc123")
    ep.refresh_from_db()
    series.refresh_from_db()
    assert ep.status == Episode.Status.PUBLISHED
    assert ep.voting_closes_at - ep.published_at == timedelta(hours=24)
    assert series.status == S.VOTING


# --- automation ------------------------------------------------------------

def test_too_early_series_is_reevaluated_on_a_later_run(series):
    ep = make_published(series, closes_in=timedelta(hours=-1))
    # The window already closed, so insert votes directly (record_vote would reject them).
    for i in range(12):
        Vote.objects.create(episode=ep, choice=ep.choices.get(label="A"), voter_id=f"x{i}", source="WEB")
    Series.objects.filter(pk=series.pk).update(status=S.VOTING, status_changed_at=timezone.now())

    automation.close_due_votes()
    series.refresh_from_db()
    assert series.status == S.VOTING  # under 48h since publish: not judged yet

    Series.objects.filter(pk=series.pk).update(status_changed_at=timezone.now() - timedelta(hours=49))
    automation.close_due_votes()
    series.refresh_from_db()
    assert series.status == S.PRODUCING


def test_revive_after_enough_interest(series, settings):
    settings.REVIVE_THRESHOLD = 3
    Series.objects.filter(pk=series.pk).update(status=S.DORMANT, status_changed_at=timezone.now() - timedelta(days=1))
    for i in range(2):
        Interest.objects.create(series=series, voter_id=f"v{i}")
    assert automation.revive_requested() == []
    Interest.objects.create(series=series, voter_id="v9")
    assert automation.revive_requested()
    series.refresh_from_db()
    assert series.status == S.REVIVED


def test_produce_episodes_respects_limit_and_reports_failures(db, settings):
    settings.DAILY_EPISODE_LIMIT = 2
    for i in range(3):
        Series.objects.create(title=f"s{i}", slug=f"s{i}", genre="HORROR", logline="x")
    lines = automation.produce_episodes(client=FakeClaude())
    assert len(lines) == 2 and Episode.objects.count() == 2
    lines = automation.produce_episodes(client=FakeClaude(stop_reason="refusal"))
    assert "FAILED" in lines[0]


# --- render manifest -------------------------------------------------------

def test_manifest_frames(series):
    ep = director.generate_next_episode(series, client=FakeClaude())
    m = render.build_manifest(ep)
    assert m["fps"] == 12 and (m["width"], m["height"]) == (1080, 1920)
    assert m["scenes"][1]["start_frame"] == 72  # 6s * 12fps
    assert m["duration_frames"] == 6 * 72 + 60
    assert [c["label"] for c in m["choices"]] == ["A", "B", "C"]


# --- youtube (mocked) ------------------------------------------------------

def test_upload_marks_published_and_declares_synthetic_media(series, tmp_path):
    ep = director.generate_next_episode(series, client=FakeClaude())
    publishing.approve(ep)
    video = tmp_path / "ep.mp4"
    video.write_bytes(b"0")
    service = mock.MagicMock()
    service.videos().insert().next_chunk.return_value = (None, {"id": "vid42"})

    with mock.patch("googleapiclient.http.MediaFileUpload"):
        vid = youtube.upload_episode(ep, str(video), service=service)

    assert vid == "vid42"
    body = service.videos().insert.call_args.kwargs["body"]
    assert body["status"]["containsSyntheticMedia"] is True
    assert "A. ตัวเลือก A" in body["snippet"]["description"]
    ep.refresh_from_db()
    assert ep.status == Episode.Status.PUBLISHED and ep.youtube_video_id == "vid42"


def test_comment_votes_disabled_by_default(series):
    ep = make_published(series)
    ep.youtube_video_id = "vid"
    service = mock.MagicMock()
    assert youtube.import_comment_votes(ep, service=service) == 0
    service.commentThreads.assert_not_called()


def test_comment_votes_when_enabled(series, settings):
    settings.YOUTUBE_COMMENT_VOTING = True
    ep = make_published(series)
    ep.youtube_video_id = "vid"
    now = timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ")

    def item(author, text):
        return {"snippet": {"topLevelComment": {"snippet": {
            "authorChannelId": {"value": author}, "textDisplay": text, "publishedAt": now}}}}

    service = mock.MagicMock()
    service.commentThreads().list().execute.side_effect = [
        {"items": [item("c1", "เลือก A"), item("c2", "สนุกมาก")], "nextPageToken": "p2"},
        {"items": [item("c3", "C!")]},
    ]
    assert youtube.import_comment_votes(ep, service=service) == 2
    assert set(ep.votes.values_list("voter_id", flat=True)) == {"yt:c1", "yt:c3"}


# --- views -----------------------------------------------------------------

def test_public_vote_flow(client, series):
    ep = make_published(series)
    url = reverse("series_detail", args=[series.slug])
    assert client.get(url).status_code == 200

    client.post(reverse("vote", args=[ep.pk]), {"choice": "A"})
    client.post(reverse("vote", args=[ep.pk]), {"choice": "C"})  # change of mind
    assert ep.votes.count() == 1 and ep.votes.get().choice.label == "C"
    page = client.get(url).content.decode()
    assert "ผลโหวตตอนนี้" in page
    assert "เปลี่ยนโหวต" in page


def test_draft_episodes_are_not_public(client, series):
    director.generate_next_episode(series, client=FakeClaude(out=episode_out(title="ความลับ")))
    assert "ความลับ" not in client.get(reverse("series_detail", args=[series.slug])).content.decode()
    assert "13TH" not in client.get(reverse("home")).content.decode()


def test_revival_request(client, series):
    Series.objects.filter(pk=series.pk).update(status=S.DORMANT)
    client.post(reverse("request_revival", args=[series.slug]))
    client.post(reverse("request_revival", args=[series.slug]))
    assert series.interests.count() == 1


def test_studio_requires_staff(client, db):
    assert client.get(reverse("studio")).status_code == 302


def test_studio_approve_and_publish(client, series):
    staff = User.objects.create_user("op", password="pw", is_staff=True)
    client.force_login(staff)
    ep = director.generate_next_episode(series, client=FakeClaude())
    assert client.get(reverse("studio")).status_code == 200
    assert client.get(reverse("studio_episode", args=[ep.pk])).status_code == 200

    client.post(reverse("studio_approve", args=[ep.pk]))
    client.post(reverse("studio_publish", args=[ep.pk]), {"youtube_video_id": "xyz"})
    ep.refresh_from_db()
    assert ep.status == Episode.Status.PUBLISHED and ep.youtube_video_id == "xyz"

    resp = client.get(reverse("studio_manifest", args=[ep.pk]))
    assert resp.json()["episode"] == 1
