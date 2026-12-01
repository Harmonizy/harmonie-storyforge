from django.db import models
from django.utils import timezone


class Series(models.Model):
    """One interactive story series. Its `status` follows the Story Evolution lifecycle."""

    class Status(models.TextChoices):
        PILOT = "PILOT", "Pilot (testing the market)"
        VOTING = "VOTING", "Voting open"
        ACTIVE = "ACTIVE", "Active"
        PRODUCING = "PRODUCING", "Producing next episode"
        DORMANT = "DORMANT", "Dormant (low engagement)"
        REVIVED = "REVIVED", "Revived"
        COMPLETED = "COMPLETED", "Completed"

    class Genre(models.TextChoices):
        HORROR = "HORROR", "Psychological Horror"
        MYSTERY = "MYSTERY", "Mystery"
        SCIFI = "SCIFI", "Science Fiction"
        COMEDY = "COMEDY", "Comedy"
        FANTASY = "FANTASY", "Fantasy"

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    genre = models.CharField(max_length=20, choices=Genre.choices)
    logline = models.TextField(help_text="One-paragraph premise.")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PILOT)
    # Story Bible: world rules, tone, visual style. Kept as JSON so the AI prompt can
    # be built from it directly without extra tables.
    story_bible = models.JSONField(default=dict, blank=True)
    # Accumulated consequences of past audience decisions (StoryState in the plan).
    story_state = models.JSONField(default=dict, blank=True)
    youtube_playlist_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status_changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name_plural = "series"

    def __str__(self):
        return self.title

    def latest_episode(self):
        return self.episodes.order_by("-number").first()


class Character(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="characters")
    name = models.CharField(max_length=100)
    personality = models.TextField(blank=True)
    appearance = models.TextField(blank=True, help_text="Used to keep visuals consistent.")
    is_alive = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.series})"


class Episode(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved by human"
        PUBLISHED = "PUBLISHED", "Published"
        VOTING_CLOSED = "VOTING_CLOSED", "Voting closed"

    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="episodes")
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    script = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    # The choice from the previous episode that this episode continues from.
    continues_from = models.ForeignKey(
        "Choice", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    youtube_video_id = models.CharField(max_length=32, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    voting_closes_at = models.DateTimeField(null=True, blank=True)
    # Lifetime views, refreshed from Windsor.ai (see AnalyticsSnapshot for the details).
    views = models.PositiveIntegerField(default=0)
    # Output of the AI quality gate: {"approved": bool, "scores": {...}, "issues": [...]}.
    quality_review = models.JSONField(default=dict, blank=True)
    video_file = models.CharField(max_length=500, blank=True, help_text="Rendered MP4 path.")

    class Meta:
        unique_together = [("series", "number")]
        ordering = ["series", "number"]

    def __str__(self):
        return f"{self.series.title} EP.{self.number:02d}"


class Scene(models.Model):
    """One shot of an episode: what the narrator says and what the image should show."""

    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name="scenes")
    order = models.PositiveIntegerField()
    narration = models.TextField()
    visual_prompt = models.TextField(help_text="Prompt for the image generator (English).")
    duration_seconds = models.FloatField(default=6.0)

    class Meta:
        unique_together = [("episode", "order")]
        ordering = ["episode", "order"]

    def __str__(self):
        return f"{self.episode} scene {self.order}"


class Choice(models.Model):
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name="choices")
    label = models.CharField(max_length=1, help_text="A, B, C ...")
    text = models.CharField(max_length=200)

    class Meta:
        unique_together = [("episode", "label")]
        ordering = ["episode", "label"]

    def __str__(self):
        return f"{self.label}. {self.text}"


class Vote(models.Model):
    """One viewer's vote. A viewer can change their mind; only the latest vote counts."""

    class Source(models.TextChoices):
        YOUTUBE_COMMENT = "YT", "YouTube comment"
        WEBSITE = "WEB", "Website"

    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name="votes")
    choice = models.ForeignKey(Choice, on_delete=models.CASCADE, related_name="votes")
    voter_id = models.CharField(max_length=128, help_text="Channel ID or website user ID.")
    source = models.CharField(max_length=3, choices=Source.choices)
    raw_text = models.TextField(blank=True)
    cast_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("episode", "voter_id")]

    def __str__(self):
        return f"{self.voter_id} -> {self.choice}"


class Interest(models.Model):
    """A viewer asking for a dormant series to come back. Enough of these revive it."""

    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="interests")
    voter_id = models.CharField(max_length=128)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("series", "voter_id")]


class AnalyticsSnapshot(models.Model):
    """Performance of one episode as of `date`, totals since it was published (via Windsor.ai)."""

    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name="snapshots")
    date = models.DateField()
    views = models.PositiveIntegerField(default=0)
    minutes_watched = models.FloatField(default=0)
    average_view_duration = models.FloatField(default=0, help_text="seconds")
    average_view_percentage = models.FloatField(default=0)
    likes = models.PositiveIntegerField(default=0)
    comments = models.PositiveIntegerField(default=0)
    shares = models.PositiveIntegerField(default=0)
    subscribers_gained = models.IntegerField(default=0)

    class Meta:
        unique_together = [("episode", "date")]
        ordering = ["-date"]


class AgentRun(models.Model):
    """A record of what the autopilot did and why, shown in the studio."""

    kind = models.CharField(max_length=40)
    summary = models.TextField()
    data = models.JSONField(default=dict, blank=True)
    ok = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class CostLog(models.Model):
    episode = models.ForeignKey(Episode, null=True, blank=True, on_delete=models.CASCADE, related_name="costs")
    provider = models.CharField(max_length=50, help_text="e.g. claude, tts, image")
    amount_thb = models.DecimalField(max_digits=10, decimal_places=2)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
