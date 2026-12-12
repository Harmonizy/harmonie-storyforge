"""Upload Shorts straight to the YouTube Data API v3 (free quota: 10,000 units a day, an upload costs
about 1,600, so about 6 uploads a day) instead of Windsor.ai's 1-upload-a-day plan.

Credentials come from the environment (set them in the Claude Code cloud environment, never in git):
    YT_CLIENT_ID, YT_CLIENT_SECRET   an OAuth client of the owner's Google Cloud project
    YT_REFRESH_TOKEN                 a refresh token for the channel with the youtube.upload scope
Only the standard library is used.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
CATEGORY_FILM_ANIMATION = "1"


class YouTubeAPIError(RuntimeError):
    pass


def configured() -> bool:
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def access_token(opener=urllib.request.urlopen) -> str:
    body = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    try:
        with opener(urllib.request.Request(TOKEN_URL, data=body, method="POST"), timeout=60) as r:
            token = json.loads(r.read()).get("access_token")
    except urllib.error.HTTPError as e:
        raise YouTubeAPIError(f"OAuth refresh failed: HTTP {e.code} {e.read()[:200]!r}") from None
    if not token:
        raise YouTubeAPIError("OAuth refresh returned no access_token")
    return token


def video_resource(params: dict) -> dict:
    """Map StoryForge's upload parameters (the same dict upload_info builds) to a YouTube video resource."""
    status = {"privacyStatus": params.get("privacy_status", "private"),
              "selfDeclaredMadeForKids": bool(params.get("made_for_kids", False))}
    if params.get("publish_at"):
        status["publishAt"] = params["publish_at"]
        status["privacyStatus"] = "private"  # YouTube requires private for a scheduled release
    return {"snippet": {"title": params["title"][:100], "description": params.get("description", "")[:5000],
                        "tags": [t for t in params.get("tags", []) if t][:30],
                        "categoryId": CATEGORY_FILM_ANIMATION, "defaultLanguage": "th", "defaultAudioLanguage": "th"},
            "status": status}


def upload_video(path: Path, params: dict, opener=urllib.request.urlopen) -> str:
    """Resumable upload of an MP4; returns the new video id."""
    token = access_token(opener)
    data = Path(path).read_bytes()
    meta = json.dumps(video_resource(params)).encode()
    start = urllib.request.Request(UPLOAD_URL, data=meta, method="POST", headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
    try:
        with opener(start, timeout=120) as r:
            location = r.headers.get("Location")
        if not location:
            raise YouTubeAPIError("YouTube returned no upload location")
        put = urllib.request.Request(location, data=data, method="PUT", headers={
            "Authorization": f"Bearer {token}", "Content-Type": "video/mp4", "Content-Length": str(len(data))})
        with opener(put, timeout=900) as r:
            result = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise YouTubeAPIError(f"YouTube upload failed: HTTP {e.code} {e.read()[:300]!r}") from None
    video_id = result.get("id")
    if not video_id:
        raise YouTubeAPIError(f"YouTube upload returned no id: {str(result)[:200]}")
    return video_id
