from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from stories.models import Character, Choice, Episode, Series, Vote
from stories.services import lifecycle, scheduler, voting
from stories.services.prompts import build_next_episode_prompt

YT = Vote.Source.YOUTUBE_COMMENT


@pytest.fixture
def series(db):
    return Series.objects.create(
        title="THE 13TH DOOR", slug="13th-door", genre=Series.Genre.HORROR,
        logline="A new door appears in your apartment every midnight.",
        story_bible={"rule": "Doors only appear at midnight"},
    )


@pytest.fixture
def episode(series):
    ep = Episode.objects.create(
        series=series, number=1, title="Door 13", script="...",
        status=Episode.Status.PUBLISHED, published_at=timezone.now(),
        voting_closes_at=timezone.now() + timedelta(hours=48),
    )
    for label, text in [("A", "เปิดประตู"), ("B", "ทำลายประตู"), ("C", "พูดตอบกลับ")]:
        Choice.objects.create(episode=ep, label=label, text=text)
    return ep


# --- parsing ---------------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("A", "A"),
    ("เลือก b ครับ", "B"),
    ("เลือกC", "C"),
    ("(C)!!", "C"),
    ("Apple", None),          # letter inside a word is not a vote
    ("A หรือ B ดี", None),     # ambiguous
    ("ไม่เลือกอะไร", None),
    ("D", None),              # not a valid choice
])
def test_parse_choice(text, expected):
    assert voting.parse_choice(text, {"A", "B", "C"}) == expected


# --- recording -------------------------------------------------------------

def test_latest_vote_per_viewer_wins(episode):
    t0 = timezone.now()
    voting.record_vote(episode, "viewer1", "A", YT, cast_at=t0)
    voting.record_vote(episode, "viewer1", "B", YT, cast_at=t0 + timedelta(minutes=5))
    assert episode.votes.count() == 1
    assert episode.votes.get().choice.label == "B"


def test_older_comment_arriving_late_does_not_override(episode):
    t0 = timezone.now()
    voting.record_vote(episode, "viewer1", "B", YT, cast_at=t0 + timedelta(minutes=5))
    voting.record_vote(episode, "viewer1", "A", YT, cast_at=t0)
    assert episode.votes.get().choice.label == "B"


def test_vote_after_close_is_ignored(episode):
    late = episode.voting_closes_at + timedelta(seconds=1)
    assert voting.record_vote(episode, "viewer1", "A", YT, cast_at=late) is None
    assert episode.votes.count() == 0


# --- tally -----------------------------------------------------------------

def _cast(episode, counts):
    t = timezone.now()
    i = 0
    for label, n in counts:
        for _ in range(n):
            voting.record_vote(episode, f"v{i}", label, YT, cast_at=t + timedelta(seconds=i))
            i += 1


def test_tally_picks_winner(episode):
    _cast(episode, [("A", 35), ("B", 12), ("C", 23)])
    d = voting.tally(episode)
    assert d.total == 70
    assert d.winner.label == "A"
    assert d.winner_share == pytest.approx(0.5)


def test_tally_below_minimum_has_no_winner(episode):
    _cast(episode, [("A", 3)])
    assert voting.tally(episode).winner is None


def test_tie_goes_to_choice_that_reached_count_first(episode):
    _cast(episode, [("C", 6), ("B", 6)])  # C reaches 6 before B does
    d = voting.tally(episode)
    assert d.tie_broken and d.winner.label == "C"


def test_close_voting_records_story_state(episode):
    _cast(episode, [("A", 10), ("B", 2)])
    voting.close_voting(episode)
    episode.refresh_from_db()
    assert episode.status == Episode.Status.VOTING_CLOSED
    assert episode.series.story_state["decisions"][0]["winner"] == "A"


# --- lifecycle -------------------------------------------------------------

def test_invalid_transition_rejected(series):
    with pytest.raises(lifecycle.InvalidTransition):
        lifecycle.transition(series, Series.Status.COMPLETED)


def test_not_judged_too_early(series):
    series.status = Series.Status.VOTING
    series.status_changed_at = timezone.now()
    series.save()
    assert lifecycle.evaluate_after_voting(series, views=0, votes=0, has_winner=False) == "VOTING"


def test_low_engagement_goes_dormant_then_revives(series):
    series.status = Series.Status.VOTING
    series.status_changed_at = timezone.now() - timedelta(hours=72)
    series.save()
    assert lifecycle.evaluate_after_voting(series, views=50, votes=2, has_winner=False) == "DORMANT"
    assert not lifecycle.maybe_revive(series, new_votes_since_dormant=5)
    assert lifecycle.maybe_revive(series, new_votes_since_dormant=25)
    assert series.status == "REVIVED"


def test_healthy_series_goes_to_producing(series):
    series.status = Series.Status.VOTING
    series.status_changed_at = timezone.now() - timedelta(hours=72)
    series.save()
    assert lifecycle.evaluate_after_voting(series, views=2000, votes=40, has_winner=True) == "PRODUCING"


# --- scheduler -------------------------------------------------------------

def test_plan_day_assigns_distinct_series(db):
    def mk(slug, status):
        return Series.objects.create(title=slug, slug=slug, genre="HORROR", logline="x", status=status)

    hot, warm = mk("hot", "PRODUCING"), mk("warm", "REVIVED")
    pilot = mk("pilot", "PILOT")
    mk("sleepy", "DORMANT")
    ep = Episode.objects.create(series=hot, number=1, title="t")
    c = Choice.objects.create(episode=ep, label="A", text="x")
    for i in range(5):
        Vote.objects.create(episode=ep, choice=c, voter_id=f"v{i}", source=YT)

    slots = {s.name: s.series for s in scheduler.plan_day()}
    assert slots == {"Discovery": pilot, "Continuation": warm, "Prime": hot}


# --- prompt & command ------------------------------------------------------

def test_prompt_includes_bible_characters_and_audience_choice(episode):
    Character.objects.create(series=episode.series, name="นิด", personality="ขี้กลัว")
    _cast(episode, [("A", 10)])
    voting.close_voting(episode)
    prompt = build_next_episode_prompt(episode.series)
    assert "Doors only appear at midnight" in prompt
    assert "นิด" in prompt
    assert "The audience chose A. \"เปิดประตู\"" in prompt


def test_close_due_votes_command(episode, capsys):
    series = episode.series
    series.status = Series.Status.VOTING
    series.status_changed_at = timezone.now() - timedelta(hours=72)
    series.save()
    episode.views = 1000
    episode.save()
    _cast(episode, [("A", 12), ("C", 3)])
    Episode.objects.filter(pk=episode.pk).update(voting_closes_at=timezone.now() - timedelta(minutes=1))

    call_command("close_due_votes")

    series.refresh_from_db()
    assert series.status == "PRODUCING"
    assert "A. เปิดประตู" in capsys.readouterr().out
