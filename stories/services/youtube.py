"""YouTube Data API connector: upload episodes and (optionally) read comment votes.

Setup (once, on your own computer):
1. Google Cloud Console -> enable "YouTube Data API v3" -> create an OAuth client
   of type "Desktop app" -> download it as client_secret.json.
2. `python manage.py youtube_auth --client-secret client_secret.json`
   This opens a browser, you log in with the channel's Google account, and the
   token is saved to settings.YOUTUBE_TOKEN_FILE.
"""
from datetime import datetime

from django.conf import settings
from django.utils import timezone

from stories.models import Episode, Vote
from stories.services import publishing, voting

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def build_service():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(settings.YOUTUBE_TOKEN_FILE, SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def episode_description(episode: Episode) -> str:
    choices = "\n".join(f"{c.label}. {c.text}" for c in episode.choices.all())
    vote_url = f"{settings.SITE_URL}/s/{episode.series.slug}/"
    return (
        f"{episode.series.title} EP.{episode.number:02d}: {episode.title}\n\n"
        f"คุณเลือกเนื้อเรื่องตอนต่อไป!\n{choices}\n\n"
        f"โหวตได้ที่: {vote_url}\n\n"
        "#Shorts #InteractiveStory\n"
        "สร้างด้วยความช่วยเหลือของ AI (ภาพ เสียง และบท) ตรวจสอบโดยทีมงานทุกตอน"
    )


def upload_episode(episode: Episode, video_path: str, publish_at: datetime | None = None, service=None) -> str:
    """Upload an APPROVED episode. Returns the YouTube video ID.

    With `publish_at`, the video is uploaded as private and YouTube publishes it at that time.
    `containsSyntheticMedia` is set because the visuals and voice are AI-generated.
    """
    from googleapiclient.http import MediaFileUpload

    if episode.status != Episode.Status.APPROVED:
        raise publishing.PublishError(f"{episode} must be approved before upload")
    service = service or build_service()
    status = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    if publish_at:
        status.update(privacyStatus="private", publishAt=publish_at.isoformat())
    else:
        status["privacyStatus"] = "public"
    body = {
        "snippet": {
            "title": f"{episode.series.title} EP.{episode.number:02d} {episode.title}"[:100],
            "description": episode_description(episode),
            "categoryId": "24",  # Entertainment
        },
        "status": status,
    }
    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = response["id"]

    if episode.series.youtube_playlist_id:
        service.playlistItems().insert(
            part="snippet",
            body={"snippet": {"playlistId": episode.series.youtube_playlist_id,
                              "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
        ).execute()

    publishing.mark_published(episode, youtube_video_id=video_id, published_at=publish_at or timezone.now())
    return video_id


def import_comment_votes(episode: Episode, service=None) -> int:
    """Read top-level comments on the episode and record them as votes.

    Used only when settings.COMMENT_VOTES == "youtube" (the Windsor.ai route is
    stories/services/windsor.py). Check the YouTube API Services Terms (derived metrics)
    for your use case before turning comment voting on.
    Returns the number of comments counted as votes.
    """
    if settings.COMMENT_VOTES != "youtube":
        return 0
    if not episode.youtube_video_id:
        return 0
    service = service or build_service()
    counted = 0
    page_token = None
    while True:
        resp = service.commentThreads().list(
            part="snippet", videoId=episode.youtube_video_id, maxResults=100,
            textFormat="plainText", pageToken=page_token,
        ).execute()
        for item in resp.get("items", []):
            top = item["snippet"]["topLevelComment"]["snippet"]
            author = top.get("authorChannelId", {}).get("value")
            if not author:
                continue
            cast_at = datetime.fromisoformat(top["publishedAt"].replace("Z", "+00:00"))
            if voting.record_vote(episode, f"yt:{author}", top["textDisplay"], Vote.Source.YOUTUBE_COMMENT, cast_at):
                counted += 1
        page_token = resp.get("nextPageToken")
        if not page_token:
            return counted
