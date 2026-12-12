#!/usr/bin/env python3
"""StoryForge: the small, deterministic half of the channel. Standard library only.

Claude Code does the creative work (writing episodes, the quality gate, the showrunner),
following CLAUDE.md. This file does everything that must be exact and repeatable:
talking to Windsor.ai, counting votes, validating episode files and building render manifests.

Data lives in git as JSON:
  series/<slug>/series.json   premise, story bible, characters, decisions, status
  series/<slug>/ep01.json     one file per episode

Run `python storyforge.py --help` for the commands.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERIES_DIR = ROOT / "series"

WINDSOR_URL = "https://connectors.windsor.ai"
VOTING_WINDOW_HOURS = int(os.environ.get("VOTING_WINDOW_HOURS", "24"))
MIN_VOTES = int(os.environ.get("MIN_VOTES", "10"))
QUALITY_MIN_SCORE = int(os.environ.get("QUALITY_MIN_SCORE", "8"))  # owner, 2026-12-05: every score 8+
LEGACY_MIN_SCORE = 7  # the gate before 2026-12-05: episodes released under it stay valid
MAX_ACTIVE_SERIES = int(os.environ.get("MAX_ACTIVE_SERIES", "6"))
DAILY_MIN_UPLOADS = int(os.environ.get("DAILY_MIN_UPLOADS", "6"))  # owner, 2026-12-08: 6 a day (YouTube Data API free quota)
WINDSOR_TIMEOUT = int(os.environ.get("WINDSOR_TIMEOUT_SECONDS", "600"))  # first pulls of a range can be slow
# Windsor.ai trial plans only return the last 30 days; raise this after upgrading.
SYNC_DAYS = int(os.environ.get("WINDSOR_HISTORY_DAYS", "30"))

SERIES_STATUSES = {"active", "paused", "completed"}
EPISODE_STATUSES = ["draft", "approved", "published", "closed"]
GENRES = {"HORROR", "MYSTERY", "SCIFI", "COMEDY", "FANTASY"}
SCORE_KEYS = ["originality", "consistency", "hook", "thai_quality"]
# Visual gate (owner, 2026-12-05): a fresh reviewer scores the rendered video's frame sheets before upload.
VISUAL_KEYS = ["readability", "staging", "color", "character", "motion"]
FPS, WIDTH, HEIGHT = 12, 1080, 1920


class StoryForgeError(Exception):
    pass


# --------------------------------------------------------------------------- files

def now() -> datetime:
    return datetime.now(timezone.utc)


def parse_ts(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def episode_path(slug: str, number: int) -> Path:
    return SERIES_DIR / slug / f"ep{number:02d}.json"


def load_series(slug: str) -> dict:
    path = SERIES_DIR / slug / "series.json"
    if not path.exists():
        raise StoryForgeError(f"no series '{slug}'")
    return read_json(path)


def save_series(series: dict) -> None:
    write_json(SERIES_DIR / series["slug"] / "series.json", series)


def load_episode(slug: str, number: int) -> dict:
    path = episode_path(slug, number)
    if not path.exists():
        raise StoryForgeError(f"no episode {slug}/ep{number:02d}.json")
    return read_json(path)


def load_episodes(slug: str) -> list[dict]:
    return [read_json(p) for p in sorted((SERIES_DIR / slug).glob("ep[0-9]*.json"))]


def all_slugs() -> list[str]:
    return sorted(p.parent.name for p in SERIES_DIR.glob("*/series.json"))


# --------------------------------------------------------------------------- validation

def validate_series(s: dict) -> list[str]:
    errors = []
    for key in ("slug", "title", "genre", "status", "logline", "bible", "characters"):
        if key not in s:
            errors.append(f"missing '{key}'")
    if s.get("genre") not in GENRES:
        errors.append(f"genre must be one of {sorted(GENRES)}")
    if s.get("status") not in SERIES_STATUSES:
        errors.append(f"status must be one of {sorted(SERIES_STATUSES)}")
    for i, c in enumerate(s.get("characters", [])):
        for key in ("name", "personality", "appearance"):
            if not str(c.get(key, "")).strip():
                errors.append(f"character {i + 1} missing '{key}'")
    return errors


def quality_passes(review: dict | None, minimum: int | None = None, keys: list[str] = SCORE_KEYS) -> bool:
    minimum = QUALITY_MIN_SCORE if minimum is None else minimum
    if not review or review.get("approved") is not True:
        return False
    scores = review.get("scores") or {}
    try:
        return all(int(scores[k]) >= minimum for k in keys)
    except (KeyError, TypeError, ValueError):
        return False


VISUAL_MIN_AVG = float(os.environ.get("VISUAL_MIN_AVG", "7.0"))   # owner 2026-12-10: average 7.0 (was 7.5),
VISUAL_MIN_SCORE = int(os.environ.get("VISUAL_MIN_SCORE", "7"))     # no score below 7; one reviewer


def visual_passes(review: dict | None) -> bool:
    """The visual gate: one fresh reviewer, average of VISUAL_KEYS >= VISUAL_MIN_AVG, none below VISUAL_MIN_SCORE."""
    if not review or not isinstance(review.get("scores"), dict):
        return False
    try:
        vals = [int(review["scores"][k]) for k in VISUAL_KEYS]
    except (KeyError, TypeError, ValueError):
        return False
    return min(vals) >= VISUAL_MIN_SCORE and sum(vals) / len(vals) >= VISUAL_MIN_AVG


def art_problems(slug: str, number: int) -> list[str]:
    """Checks a script can make on the scene art: every scene drawn, and something animated in each."""
    ep = load_episode(slug, number)
    art = SERIES_DIR / slug / "art" / f"ep{number:02d}"
    out = []
    for k in range(1, len(ep.get("scenes", [])) + 1):
        f = art / f"scene{k}.svg"
        if not f.exists():
            out.append(f"scene{k}.svg missing")
            continue
        text = f.read_text(encoding="utf-8")
        if "fx-" not in text and 'class="alt' not in text and 'class="wf' not in text and 'data-char=' not in text:
            out.append(f"scene{k}: nothing animated")
    return out


CAMERA_MOVES = ("in", "out", "up", "down", "left", "right", "still")
SFX = ("pop", "whoosh", "tick", "boing", "sting", "chime", "scare")  # synthesised in audio.py  # render/render.mjs MOVES


def validate_episode(ep: dict, expected_number: int | None = None) -> list[str]:
    errors = []
    if expected_number is not None and ep.get("number") != expected_number:
        errors.append(f"number is {ep.get('number')}, file name says {expected_number}")
    if not str(ep.get("title", "")).strip():
        errors.append("missing title")
    if ep.get("status") not in EPISODE_STATUSES:
        errors.append(f"status must be one of {EPISODE_STATUSES}")

    scenes = ep.get("scenes") or []
    if not 3 <= len(scenes) <= 14:
        errors.append(f"needs 3-14 scenes, has {len(scenes)}")
    total = 0.0
    for i, sc in enumerate(scenes, 1):
        if not str(sc.get("narration", "")).strip():
            errors.append(f"scene {i}: empty narration")
        if not str(sc.get("visual_prompt", "")).strip():
            errors.append(f"scene {i}: empty visual_prompt")
        if sc.get("camera") and sc["camera"] not in CAMERA_MOVES:
            errors.append(f"scene {i}: camera must be one of {CAMERA_MOVES}")
        if sc.get("sfx") and sc["sfx"] not in SFX:
            errors.append(f"scene {i}: sfx must be one of {SFX}")
        if "speaker" in sc and not (isinstance(sc["speaker"], str) and sc["speaker"].strip()):
            errors.append(f"scene {i}: speaker must be a name (leave it out when the lead speaks)")
        d = sc.get("duration_seconds")
        if not isinstance(d, (int, float)) or not 2 <= d <= 12:
            errors.append(f"scene {i}: duration_seconds must be 2-12")
        else:
            total += d
    if scenes and not 15 <= total <= 120:
        errors.append(f"total duration {total:g}s, must be 15-120s")

    choices = ep.get("choices") or []
    if ep.get("standalone"):  # a self-contained clip: no vote; an optional 'question' for the comments
        if choices:
            errors.append("a standalone episode has no choices (it may end on an optional 'question')")
        choices = None
    labels = sorted(str(c.get("label", "")).strip().upper() for c in choices or [])
    if choices is not None and labels != ["A", "B", "C"]:
        errors.append(f"choices must be exactly A, B, C (got {labels})")
    texts = [str(c.get("text", "")).strip() for c in choices or []]
    if any(not t for t in texts):
        errors.append("every choice needs text")
    elif len(set(texts)) != len(texts):
        errors.append("choices must be different")

    # An approved episode must pass today's gate; one already released passed the gate of its day.
    minimum = QUALITY_MIN_SCORE if ep.get("status") == "approved" else min(QUALITY_MIN_SCORE, LEGACY_MIN_SCORE)
    if ep.get("status") in ("approved", "published", "closed") and not quality_passes(ep.get("quality"), minimum):
        errors.append(f"status '{ep.get('status')}' needs a passing quality review (all scores >= {minimum})")
    if ep.get("status") in ("published", "closed"):
        if not ep.get("youtube_video_id"):
            errors.append("published episode needs youtube_video_id")
        if not parse_ts(ep.get("published_at")):
            errors.append("published episode needs published_at (ISO 8601)")
    return errors


def validate_all() -> dict[str, list[str]]:
    problems = {}
    for slug in all_slugs():
        errs = validate_series(load_series(slug))
        if errs:
            problems[f"{slug}/series.json"] = errs
        for p in sorted((SERIES_DIR / slug).glob("ep[0-9]*.json")):
            m = re.fullmatch(r"ep(\d+)\.json", p.name)
            try:
                ep = read_json(p)
            except json.JSONDecodeError as e:
                problems[f"{slug}/{p.name}"] = [f"invalid JSON: {e}"]
                continue
            errs = validate_episode(ep, int(m.group(1)) if m else None)
            if ep.get("status") in ("approved", "published", "closed"):
                errs += [f"missing art series/{slug}/art/ep{ep.get('number', 0):02d}/{a}" for a in missing_art(slug, ep)]
            if errs:
                problems[f"{slug}/{p.name}"] = errs
    return problems


# --------------------------------------------------------------------------- votes

# A choice letter on its own: "A", "เลือก B", "c!", "(C)". "Apple" does not count as A.
_CHOICE_RE = re.compile(r"(?<![A-Za-z])([A-Za-z])(?![A-Za-z])")


def parse_choice(text: str, labels=("A", "B", "C")) -> str | None:
    """The single choice in a comment, or None if there is none or it names more than one."""
    found = {m.upper() for m in _CHOICE_RE.findall(text or "")} & set(labels)
    return found.pop() if len(found) == 1 else None


def tally(comments: list[dict], closes_at: datetime | None, min_votes: int = MIN_VOTES) -> dict:
    """Count one vote per author (their latest valid comment before closing).

    Ties go to whichever tied choice reached its final count first.
    """
    latest: dict[str, tuple[datetime, str]] = {}
    for c in comments:
        author = str(c.get("author") or "").strip()
        label = parse_choice(c.get("text", ""))
        at = parse_ts(c.get("published_at"))
        if not author or not label or not at or (closes_at and at > closes_at):
            continue
        if author not in latest or at >= latest[author][0]:
            latest[author] = (at, label)

    counts = {"A": 0, "B": 0, "C": 0}
    reached = {}
    for i, (at, label) in enumerate(sorted(latest.values())):
        counts[label] += 1
        reached[label] = i
    total = sum(counts.values())
    winner = None
    if total >= min_votes:
        top = max(counts.values())
        leaders = sorted((l for l in counts if counts[l] == top), key=lambda l: reached[l])
        winner = leaders[0]
    return {"total": total, "counts": counts, "winner": winner}


# --------------------------------------------------------------------------- Windsor.ai

VIDEO_FIELDS = ["date", "video", "views", "estimated_minutes_watched", "average_view_duration",
                "average_view_percentage", "likes", "comments", "shares", "subscribers_gained"]
COMMENT_FIELDS = ["comment_id", "comment_video_id", "comment_text", "comment_author", "comment_published_at"]


YOUTUBE_ACCOUNT = os.environ.get("WINDSOR_YOUTUBE_ACCOUNT", "144419")  # Windsor.ai account id of the channel


def _windsor(path: str, params: dict, body: dict | None = None, opener=None):
    """Call the Windsor.ai Connectors API. The key travels in the URL, so never print the URL."""
    key = os.environ.get("WINDSOR_API_KEY", "")
    if not key:
        raise StoryForgeError("WINDSOR_API_KEY is not set")
    url = f"{WINDSOR_URL}/{path}?{urllib.parse.urlencode({'api_key': key, **params})}"
    headers = {"User-Agent": "storyforge"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with (opener or urllib.request.urlopen)(req, timeout=WINDSOR_TIMEOUT) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise StoryForgeError(f"network error talking to Windsor.ai ({type(e).__name__})") from None
    try:
        parsed = json.loads(raw)
    except ValueError:
        raise StoryForgeError(f"Windsor.ai returned HTTP {status} with a non-JSON body") from None
    if status != 200 or (isinstance(parsed, dict) and parsed.get("error")):
        err = parsed.get("error") or parsed.get("detail") if isinstance(parsed, dict) else None
        msg = err.get("message") if isinstance(err, dict) else err
        raise StoryForgeError(f"Windsor.ai HTTP {status}: {str(msg or 'unknown error').replace(key, '***')}")
    return parsed


def windsor_query(fields: list[str], *, date_from=None, date_to=None, date_preset=None, opener=None) -> list[dict]:
    """GET a Windsor.ai YouTube query."""
    params = {"fields": ",".join(fields), "select_accounts": YOUTUBE_ACCOUNT}
    if date_preset:
        params["date_preset"] = date_preset
    if date_from:
        params["date_from"] = str(date_from)
    if date_to:
        params["date_to"] = str(date_to)
    body = _windsor("youtube", params, opener=opener)
    return body.get("data", []) if isinstance(body, dict) else body


def windsor_action(action: str, params: dict, opener=None):
    """Run a Windsor.ai YouTube write action (upload_video, reply_to_comment, ...) on the channel."""
    return _windsor("youtube/actions", {}, {"account": YOUTUBE_ACCOUNT, "action": action, "params": params}, opener=opener)


def _find_key(obj, key):
    if isinstance(obj, dict):
        if obj.get(key):
            return obj[key]
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            found = _find_key(v, key)
            if found:
                return found
    if isinstance(obj, str) and key == "video_id":
        m = re.search(r"watch\?v=([\w-]{11})", obj)
        return m.group(1) if m else None
    return None


def _num(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def sync(opener=None) -> list[str]:
    """Pull stats and comment votes for every published episode into its JSON file."""
    since = now() - timedelta(days=SYNC_DAYS)
    tracked = {}
    for slug in all_slugs():
        for ep in load_episodes(slug):
            published = parse_ts(ep.get("published_at"))
            if (ep.get("status") in ("published", "closed") and ep.get("youtube_video_id")
                    and published and since <= published <= now()):
                tracked[ep["youtube_video_id"]] = (slug, ep)
    if not tracked:
        return [f"sync: no episodes published in the last {SYNC_DAYS} days"]
    date_from = min(parse_ts(ep["published_at"]) for _, ep in tracked.values()).date()
    date_to = now().date()

    stats = defaultdict(lambda: defaultdict(float))
    for r in windsor_query(VIDEO_FIELDS, date_from=date_from, date_to=date_to, opener=opener):
        vid = r.get("video")
        if vid not in tracked:
            continue
        t, views = stats[vid], _num(r.get("views"))
        for f in ("views", "estimated_minutes_watched", "likes", "comments", "shares", "subscribers_gained"):
            t[f] += _num(r.get(f))
        t["_pct"] += _num(r.get("average_view_percentage")) * views  # weight daily averages by views

    comments = defaultdict(list)
    open_ids = [v for v, (_, ep) in tracked.items() if ep["status"] == "published"]
    if open_ids:
        for r in windsor_query(COMMENT_FIELDS, date_from=date_from, date_to=date_to, opener=opener):
            if r.get("comment_video_id") in open_ids:
                comments[r["comment_video_id"]].append({
                    "author": r.get("comment_author"), "text": r.get("comment_text"),
                    "published_at": r.get("comment_published_at"),
                })

    report = []
    for vid, (slug, ep) in tracked.items():
        if vid in stats:
            t = stats[vid]
            views = int(t["views"])
            ep["stats"] = {
                "views": views, "minutes_watched": round(t["estimated_minutes_watched"], 1),
                "average_view_percentage": round(t["_pct"] / views, 1) if views else 0,
                "likes": int(t["likes"]), "comments": int(t["comments"]), "shares": int(t["shares"]),
                "subscribers_gained": int(t["subscribers_gained"]), "synced_at": now().isoformat(timespec="seconds"),
            }
        if ep["status"] == "published" and not ep.get("standalone"):
            ep["votes"] = tally(comments.get(vid, []), voting_closes_at(ep))
        write_json(episode_path(slug, ep["number"]), ep)
        report.append(f"sync: {slug} ep{ep['number']:02d} views={ep.get('stats', {}).get('views', 0)} "
                      f"votes={ep.get('votes', {}).get('total', '-')}")
    return report


def voting_closes_at(ep: dict) -> datetime | None:
    """When voting ends: the time fixed at publishing (what the video description promised),
    else published_at + VOTING_WINDOW_HOURS. A standalone episode has no vote."""
    if ep.get("standalone"):
        return None
    if parse_ts(ep.get("voting_closes_at")):
        return parse_ts(ep["voting_closes_at"])
    published = parse_ts(ep.get("published_at"))
    return published + timedelta(hours=VOTING_WINDOW_HOURS) if published else None


def close_due_votes(at: datetime | None = None) -> list[str]:
    """Close voting on published episodes whose window has ended; record the decision."""
    at = at or now()
    report = []
    for slug in all_slugs():
        series = load_series(slug)
        for ep in load_episodes(slug):
            closes = voting_closes_at(ep)
            if ep.get("status") != "published" or not closes or closes > at:
                continue
            votes = ep.get("votes") or tally([], closes)
            ep["status"] = "closed"
            write_json(episode_path(slug, ep["number"]), ep)
            winner_text = next((c["text"] for c in ep["choices"] if c["label"] == votes["winner"]), None)
            series.setdefault("decisions", []).append({
                "episode": ep["number"], "winner": votes["winner"], "winner_text": winner_text,
                "counts": votes["counts"],
            })
            save_series(series)
            report.append(f"votes: {slug} ep{ep['number']:02d} closed, winner={votes['winner'] or 'none (too few votes)'}")
    return report


# --------------------------------------------------------------------------- status / manifest

def next_action(slug: str) -> str:
    """What the series needs next, for Claude Code's daily routine."""
    series = load_series(slug)
    if series["status"] != "active":
        return f"nothing ({series['status']})"
    eps = load_episodes(slug)
    if not eps:
        return "write ep01 (pilot)"
    last = eps[-1]
    n = last["number"]
    if last["status"] == "draft":
        return f"quality-review ep{n:02d}" if not last.get("quality") else f"fix ep{n:02d} (failed quality review)"
    if last["status"] == "approved":
        return f"upload ep{n:02d} (render, stage-video, upload_video, then publish)"
    if last["status"] == "published" and last.get("standalone"):
        return f"write ep{n + 1:02d} (standalone, no vote to wait for)"
    if last["status"] == "published":
        return f"wait: voting on ep{n:02d} closes {voting_closes_at(last).astimezone(BANGKOK).isoformat(timespec='minutes')}"
    decision = next((d for d in reversed(series.get("decisions", [])) if d["episode"] == n), None)
    if decision and decision["winner"]:
        return f"write ep{n + 1:02d} (audience chose {decision['winner']})"
    return f"showrunner: ep{n:02d} closed without enough votes (pause, or continue anyway)"


def channel_report() -> dict:
    """Everything the showrunner reads, in one JSON document."""
    out = []
    for slug in all_slugs():
        s = load_series(slug)
        eps = load_episodes(slug)
        out.append({
            "slug": slug, "title": s["title"], "genre": s["genre"], "status": s["status"],
            "logline": s["logline"], "learnings": s["bible"].get("learnings", []),
            "next_action": next_action(slug),
            "recent_episodes": [
                {"number": e["number"], "title": e["title"], "status": e["status"],
                 "stats": e.get("stats"), "votes": e.get("votes")}
                for e in eps[-5:]
            ],
        })
    live = sum(1 for s in out if s["status"] == "active")
    return {"series": out, "active_series": live, "max_active_series": MAX_ACTIVE_SERIES}


def build_manifest(slug: str, number: int) -> dict:
    series = load_series(slug)
    ep = load_episode(slug, number)
    scenes, start = [], 0
    for i, sc in enumerate(ep["scenes"], 1):
        frames = round(sc["duration_seconds"] * FPS)
        scenes.append({"order": i, "narration": sc["narration"], "visual_prompt": sc["visual_prompt"],
                       "start_frame": start, "duration_frames": frames, "talk": sc.get("talk", not sc.get("speaker")),
                       **{k: sc[k] for k in ("camera", "speaker", "sfx") if sc.get(k)}})
        start += frames
    return {
        "series": series["title"], "series_slug": slug, "genre": series["genre"],
        "episode": number, "title": ep["title"],
        "width": WIDTH, "height": HEIGHT, "fps": FPS, "duration_frames": start + 5 * FPS,
        "scenes": scenes, "choices": ep.get("choices") or [],
        "standalone": bool(ep.get("standalone")), "question": ep.get("question"),
        "characters": [{"name": c["name"], "appearance": c["appearance"]} for c in series["characters"]],
        "visual_style": series["bible"].get("visual_style", ""),
        "pixel": int(os.environ.get("PIXEL_ART") or series.get("pixel", 0)),  # pixel-art block size (0 = smooth)
        "accent": series.get("accent", "red"),  # pixel palette accent: red (default) | neon
    }


def publish(slug: str, number: int, video_id: str, published_at: str | None = None) -> str:
    path = episode_path(slug, number)
    ep = load_episode(slug, number)
    if ep["status"] != "approved":
        raise StoryForgeError(f"ep{number:02d} is '{ep['status']}', only an approved episode can be published")
    released = published_at or now().isoformat(timespec="seconds")
    ep.update(status="published", youtube_video_id=video_id, published_at=released)
    if ep.get("standalone"):
        write_json(path, ep)
        return f"{slug} ep{number:02d} published as {video_id} (standalone, no vote)"
    ep["voting_closes_at"] = (parse_ts(released) + timedelta(hours=VOTING_WINDOW_HOURS)).isoformat(timespec="seconds")
    write_json(path, ep)
    return f"{slug} ep{number:02d} published as {video_id}; voting closes {voting_closes_at(ep).isoformat(timespec='minutes')}"


# --------------------------------------------------------------------------- video + upload

BANGKOK = timezone(timedelta(hours=7))
# Daily public release times, Bangkok time (comma-separated HH:MM).
UPLOAD_SLOTS = [s.strip() for s in os.environ.get("UPLOAD_SLOTS", "16:00,17:00,18:00,19:00,20:00,21:30").split(",") if s.strip()]
LONG_UPLOAD_SLOTS = [s.strip() for s in os.environ.get("LONG_UPLOAD_SLOTS", "21:00").split(",") if s.strip()]
VIDEOS_BRANCH = os.environ.get("VIDEOS_BRANCH", "videos")
UPLOAD_RATE_LIMIT_WAITS = (75, 120, 180)  # seconds to wait when YouTube rate-limits an upload
MEDIA_DIR = ROOT / "media"


def art_dir(slug: str, number: int) -> Path:
    return SERIES_DIR / slug / "art" / f"ep{number:02d}"


def missing_art(slug: str, ep: dict) -> list[str]:
    d = art_dir(slug, ep["number"])
    return [f"scene{i}.svg" for i in range(1, len(ep.get("scenes") or []) + 1) if not (d / f"scene{i}.svg").exists()]


def video_path(slug: str, number: int) -> Path:
    return MEDIA_DIR / f"{slug}-ep{number:02d}.mp4"


def frame_sheets(slug: str, number: int) -> list[Path]:
    """Frame sheets for the visual reviewer: one frame per second, 6 per row, 3 rows per sheet,
    plus a motion strip (4 frames a second of the first 3 seconds) to judge animation."""
    video = video_path(slug, number)
    if not video.exists():
        raise StoryForgeError(f"render {slug} ep{number:02d} first")
    out = MEDIA_DIR / "review"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{slug}-ep{number:02d}"
    for old in out.glob(f"{stem}-*.png"):
        old.unlink()
    run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
    run("-i", str(video), "-vf", "fps=1,scale=270:480,tile=6x3", str(out / f"{stem}-sheet%d.png"))
    run("-t", "3", "-i", str(video), "-vf", "fps=4,scale=270:480,tile=6x2", "-frames:v", "1",
        str(out / f"{stem}-motion.png"))
    return sorted(out.glob(f"{stem}-*.png"))


END_CARD_SECONDS = 5


def voice_dir(slug: str, number: int) -> Path:
    return SERIES_DIR / slug / "voice" / f"ep{number:02d}"


def _voice_tag(narration: str, voice: str) -> str:
    import hashlib
    return hashlib.sha256(f"{voice}|{narration}".encode()).hexdigest()[:16]


def saved_voice(slug: str, number: int, scene: int, narration: str, voice: str) -> Path | None:
    """The committed voice clip for a scene, if it was made from this exact narration and voice.

    Clips live in git (series/<slug>/voice/epNN/) so re-renders and long-form compilations
    never spend TTS quota again.
    """
    d = voice_dir(slug, number)
    try:
        index = json.loads((d / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    clip = d / f"scene{scene}.m4a"
    return clip if index.get(str(scene)) == _voice_tag(narration, voice) and clip.exists() else None


def save_voice(slug: str, number: int, scene: int, narration: str, voice: str, raw: Path) -> Path:
    d = voice_dir(slug, number)
    d.mkdir(parents=True, exist_ok=True)
    clip = d / f"scene{scene}.m4a"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-ac", "1",
                        "-c:a", "aac", "-b:a", "64k", str(clip)], capture_output=True, text=True)
    if r.returncode != 0:
        raise StoryForgeError(f"could not save voice clip: {r.stderr.strip()[-300:]}")
    index_path = d / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    index[str(scene)] = _voice_tag(narration, voice)
    write_json(index_path, index)
    return clip


def prepare_audio(slug: str, number: int, manifest: dict, work: Path) -> dict:
    """Add voice-over (saved clips, else a TTS provider) and music to a manifest.

    Scenes are stretched so each voice clip fits; the mixed track's path goes in "audio".
    """
    import audio

    series = load_series(slug)
    if series.get("tts_order"):  # a series keeps one narrator: e.g. ["gemini"]
        order = list(series["tts_order"])
        if os.environ.get("TTS_LAST_RESORT") == "1" and "vachana" not in order:
            order.append("vachana")  # owner: VachanaTTS only when nothing else can voice today's upload
        os.environ["TTS_ORDER"] = ",".join(order)
    voice = series.get("voice") or audio.default_voice()
    # A scene with "speaker" uses that character's voice from the series' "voices", else the lead's.
    voices = [(series.get("voices") or {}).get(s.get("speaker") or "", voice) for s in manifest["scenes"]]
    planned = [s["duration_frames"] / manifest["fps"] for s in manifest["scenes"]]
    clips: list[Path | None] = [saved_voice(slug, number, i + 1, s["narration"], voices[i])
                                for i, s in enumerate(manifest["scenes"])]
    missing = [i for i, c in enumerate(clips) if not c]
    providers = audio.tts_providers()
    if missing and providers[:1] == ["gemini"]:
        # The whole episode in one Gemini request: the free quota counts requests, not seconds.
        try:
            raws = audio.gemini_episode([manifest["scenes"][i]["narration"] for i in missing],
                                        [voices[i] for i in missing])
            for i, data in zip(missing, raws):
                raw = work / f"gemini-scene{i + 1}.wav"
                raw.write_bytes(data)
                clips[i] = save_voice(slug, number, i + 1, manifest["scenes"][i]["narration"], voices[i], raw)
        except audio.AudioError as e:
            print(f"warning: one-request Gemini voice-over failed ({str(e)[:160]}); trying the next provider",
                  file=sys.stderr)
            # Never a second Gemini request for the same lines: the next providers voice them per scene.
            os.environ["TTS_ORDER"] = ",".join(p for p in providers if p != "gemini")
    if audio.tts_configured() and not all(clips):
        cache = MEDIA_DIR / "tts"
        try:
            for i, s in enumerate(manifest["scenes"]):
                if not clips[i]:
                    raw = audio.synthesize(s["narration"], audio.tts_cache_path(cache, s["narration"], voices[i]),
                                           voices[i], eleven_voice=series.get("elevenlabs_voice"),
                                           vachana_voice=series.get("vachana_voice"))
                    clips[i] = save_voice(slug, number, i + 1, s["narration"], voices[i], raw)
        except audio.AudioError as e:
            raise StoryForgeError(f"voice-over failed: {e}") from None
    if providers and not all(clips):  # a voice was expected: never ship a silent episode
        raise StoryForgeError("voice-over failed: no TTS provider could voice every scene today")
    lengths = [audio.duration(c) if c else None for c in clips]
    seconds = audio.fit_scenes(planned, lengths)
    start = 0
    for s, sec in zip(manifest["scenes"], seconds):
        s["duration_frames"] = round(sec * manifest["fps"])
        s["start_frame"] = start
        start += s["duration_frames"]
    manifest["duration_frames"] = start + END_CARD_SECONDS * manifest["fps"]
    try:
        track = audio.build_soundtrack(manifest["scenes"], [s["duration_frames"] / manifest["fps"] for s in manifest["scenes"]],
                                       END_CARD_SECONDS, manifest["genre"], work, clips)
    except audio.AudioError as e:
        raise StoryForgeError(f"soundtrack failed: {e}") from None
    manifest["audio"] = str(track)
    manifest["voice"] = voice if any(clips) else None
    return manifest


def render(slug: str, number: int) -> Path:
    """Render the episode to media/<slug>-epNN.mp4: voice + music, then render/render.mjs."""
    ep = load_episode(slug, number)
    missing = missing_art(slug, ep)
    if missing:
        raise StoryForgeError(f"{slug} ep{number:02d} is missing art: {', '.join(missing)}")
    MEDIA_DIR.mkdir(exist_ok=True)
    out = video_path(slug, number)
    with tempfile.TemporaryDirectory() as tmp:
        m = prepare_audio(slug, number, build_manifest(slug, number), Path(tmp))
        manifest = MEDIA_DIR / f"{slug}-ep{number:02d}.manifest.json"
        write_json(manifest, m)
        result = subprocess.run(["node", str(ROOT / "render" / "render.mjs"), str(manifest), str(art_dir(slug, number)), str(out)],
                                capture_output=True, text=True)
    if result.returncode != 0:
        raise StoryForgeError(f"render failed: {(result.stderr or result.stdout).strip()[-800:]}")
    return out


def _git(*args, cwd=None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd or ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise StoryForgeError(f"git {args[0]} failed: {r.stderr.strip()[-400:]}")
    return r.stdout.strip()


def github_repo() -> str:
    """owner/name of the GitHub repository, from STORYFORGE_GITHUB_REPO or the origin remote."""
    if os.environ.get("STORYFORGE_GITHUB_REPO"):
        return os.environ["STORYFORGE_GITHUB_REPO"]
    url = _git("remote", "get-url", "origin")
    parts = re.sub(r"\.git$", "", url.rstrip("/")).replace(":", "/").split("/")
    return f"{parts[-2]}/{parts[-1]}"


def stage_file(src: Path, label: str, push=True) -> str:
    """Publish a rendered MP4 at a public URL that Windsor.ai's upload_video can download.

    The file goes to the VIDEOS_BRANCH branch as a single-commit branch that is replaced
    every time, so old videos do not pile up in the repository. Needs a public repository.
    """
    if not src.exists():
        raise StoryForgeError(f"no video media/{src.name}; render it first")
    if src.stat().st_size > 100 * 1024 * 1024:
        raise StoryForgeError("video is over 100 MB, the Windsor.ai upload limit")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy2(src, Path(tmp) / src.name)
        _git("init", "-q", cwd=tmp)
        _git("-c", "user.name=StoryForge", "-c", "user.email=storyforge@users.noreply.github.com",
             "commit", "-q", "--allow-empty", "-m", "placeholder", cwd=tmp)
        _git("add", src.name, cwd=tmp)
        _git("-c", "user.name=StoryForge", "-c", "user.email=storyforge@users.noreply.github.com",
             "commit", "-q", "--amend", "-m", f"Video for {label}", cwd=tmp)
        sha = _git("rev-parse", "HEAD", cwd=tmp)
        if push:
            _git("push", "-q", "--force", _git("remote", "get-url", "origin"), f"HEAD:refs/heads/{VIDEOS_BRANCH}", cwd=tmp)
    return f"https://raw.githubusercontent.com/{github_repo()}/{sha}/{src.name}"


def stage_video(slug: str, number: int, push=True) -> str:
    return stage_file(video_path(slug, number), f"{slug} ep{number:02d}", push)


def _taken_slots() -> set:
    taken = {parse_ts(e.get("published_at")) for s in all_slugs() for e in load_episodes(s) if e.get("published_at")}
    taken |= {parse_ts(c.get("published_at")) for s in all_slugs() for c in load_series(s).get("compilations", [])}
    return taken


def next_upload_slot(at: datetime | None = None, slots: list[str] | None = None) -> datetime:
    """The next release time (Bangkok) from `slots` at least an hour away that nothing uses yet."""
    at = (at or now()).astimezone(BANGKOK)
    taken = _taken_slots()
    day = at.date()
    for _ in range(30):
        for hhmm in sorted(slots or UPLOAD_SLOTS):
            h, m = (int(x) for x in hhmm.split(":"))
            slot = datetime(day.year, day.month, day.day, h, m, tzinfo=BANGKOK)
            if slot >= at + timedelta(hours=1) and slot not in taken:
                return slot
        day += timedelta(days=1)
    raise StoryForgeError("no free upload slot in the next 30 days")


def upload_info(slug: str, number: int, at: datetime | None = None) -> dict:
    """The parameters for Windsor.ai's youtube upload_video action, ready to pass as-is."""
    series = load_series(slug)
    ep = load_episode(slug, number)
    if ep["status"] != "approved":
        raise StoryForgeError(f"ep{number:02d} is '{ep['status']}', only an approved episode can be uploaded")
    choices = "\n".join(f"{c['label']} – {c['text']}" for c in ep.get("choices") or [])
    title = (f"{ep['title']} | {series['title']}" if ep.get("standalone")
             else f"{series['title']} EP.{number:02d} | {ep['title']}")
    if len(title) > 90:
        title = title[:89] + "…"
    description = (
        f"{series['logline']}\n\n"
        + (f"{ep['question']}\n\n" if ep.get("question") else "") +
        "เรื่องและภาพในคลิปนี้สร้างด้วย AI\n#Shorts "
        + ("#ขจี " if slug.startswith("khajee") else "#เรื่องผี " if series.get("genre") == "HORROR" else "") + "#เรื่องสั้น"
    ) if ep.get("standalone") else (
        f"{series['logline']}\n\nคุณจะเลือกทางไหน?\n{choices}\n\n"
        f"คอมเมนต์ A, B หรือ C ภายใน {VOTING_WINDOW_HOURS} ชั่วโมง — ทางที่ได้โหวตมากที่สุดคือตอนต่อไป\n\n"
        "เรื่องและภาพในคลิปนี้สร้างด้วย AI\n#Shorts #เรื่องสั้น #เลือกเองได้"
    )
    genre_tags = {"HORROR": "สยองขวัญ", "MYSTERY": "ลึกลับ", "SCIFI": "ไซไฟ", "COMEDY": "ตลก", "FANTASY": "แฟนตาซี"}
    return {
        "video_url": None,  # fill in from `storyforge.py stage-video`
        "title": title,
        "description": description,
        "tags": ["Shorts", "interactive story", series["title"], genre_tags.get(series["genre"], "")],
        "category_id": "24",  # Entertainment
        "made_for_kids": False,
        "privacy_status": "private",  # YouTube makes it public at publish_at
        "publish_at": next_upload_slot(at).isoformat(),
    }


def releases_on(day) -> int:
    """Shorts released (or scheduled) on a Bangkok calendar day."""
    return sum(1 for s in all_slugs() for e in load_episodes(s)
               if parse_ts(e.get("published_at")) and parse_ts(e["published_at"]).astimezone(BANGKOK).date() == day)


def upload(slug: str, number: int, opener=None, push=True, now_: bool = False) -> str:
    """Render (if needed), stage, upload via Windsor.ai and mark the episode published.

    Normally the video is private until its release slot; with now_ it goes public at once.
    """
    if not video_path(slug, number).exists():
        render(slug, number)
    if not visual_passes(load_episode(slug, number).get("visual_quality")):
        raise StoryForgeError(f"{slug} ep{number:02d} needs a passing visual review (visual_quality: average >= "
                              f"{VISUAL_MIN_AVG}, no score below {VISUAL_MIN_SCORE}) of the rendered video before upload")
    params = upload_info(slug, number)
    today = now().astimezone(BANGKOK).date()
    if (not now_ and parse_ts(params["publish_at"]).astimezone(BANGKOK).date() != today
            and releases_on(today) < DAILY_MIN_UPLOADS):
        now_ = True  # today's slots are used up but today still has fewer than DAILY_MIN_UPLOADS: release now
    if now_:
        params["privacy_status"] = "public"
        params.pop("publish_at")
    import youtube_api
    if youtube_api.configured() and os.environ.get("UPLOADER", "auto") != "windsor":
        # owner, 2026-12-07: YouTube Data API directly (about 6 uploads a day free) instead of Windsor's 1 a day
        try:
            video_id = youtube_api.upload_video(video_path(slug, number), params, **({"opener": opener} if opener else {}))
        except youtube_api.YouTubeAPIError as e:
            raise StoryForgeError(str(e)) from None
        released = params.get("publish_at") or now().isoformat(timespec="seconds")
        publish(slug, number, video_id, released)
        return f"{slug} ep{number:02d} uploaded: https://www.youtube.com/watch?v={video_id} (public {'now' if now_ else 'at ' + released})"
    params["video_url"] = stage_video(slug, number, push=push)
    result = None
    for attempt in range(len(UPLOAD_RATE_LIMIT_WAITS) + 1):
        try:
            result = windsor_action("upload_video", params, opener=opener)
            break
        except StoryForgeError as e:
            # A rate-limit refusal means nothing was uploaded, so trying again cannot duplicate it.
            if "rate-limit" not in str(e) or attempt == len(UPLOAD_RATE_LIMIT_WAITS):
                raise
            time.sleep(UPLOAD_RATE_LIMIT_WAITS[attempt])
    video_id = _find_key(result, "video_id")
    if not video_id:
        raise StoryForgeError(f"upload_video returned no video id: {str(result)[:300]}")
    released = params.get("publish_at") or now().isoformat(timespec="seconds")
    publish(slug, number, video_id, released)
    return f"{slug} ep{number:02d} uploaded: https://www.youtube.com/watch?v={video_id} (public {'now' if now_ else 'at ' + released})"


# --------------------------------------------------------------------------- long-form compilations

LONG_MIN_EPISODES = 3
LONG_EVERY_DAYS = 7
CARD_SECONDS = 4


def released_episodes(slug: str) -> list[dict]:
    return [e for e in load_episodes(slug) if e.get("status") in ("published", "closed") and e.get("youtube_video_id")]


def compile_due(slug: str, at: datetime | None = None) -> list[int]:
    """Episode numbers for a new long-form video, or [] when none is due.

    Due when at least LONG_MIN_EPISODES episodes are out and there are new ones since the last
    compilation, which was LONG_EVERY_DAYS or more ago (immediately when the series completed).
    """
    at = at or now()
    series = load_series(slug)
    eps = [e["number"] for e in released_episodes(slug)]
    if len(eps) < LONG_MIN_EPISODES:
        return []
    last = (series.get("compilations") or [None])[-1]
    if last and max(last["episodes"]) >= eps[-1]:
        return []
    if last and series["status"] != "completed":
        last_at = parse_ts(last.get("published_at"))
        if last_at and at - last_at < timedelta(days=LONG_EVERY_DAYS):
            return []
    return eps


def _chapter_time(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _ff_seg(args: list[str]) -> None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise StoryForgeError(f"ffmpeg failed: {r.stderr.strip()[-500:]}")


def _seconds(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def compilation_cards(slug: str, numbers: list[int]) -> list[dict]:
    series = load_series(slug)
    decisions = {d["episode"]: d for d in series.get("decisions", [])}
    first_art = art_dir(slug, numbers[0]) / "scene1.svg"
    cards = [{"kicker": "STORYFORGE · เรื่องเต็ม", "title": series["title"], "subtitle": series["logline"],
              "art": str(first_art) if first_art.exists() else None}]
    for n in numbers:
        ep = load_episode(slug, n)
        prev = decisions.get(n - 1)
        if prev and prev.get("winner"):
            votes = sum((prev.get("counts") or {}).values())
            sub = f"ผู้ชมเลือก {prev['winner']}: {prev['winner_text']} ({votes} โหวต)"
        else:
            sub = "ตอนแรก" if n == 1 else ""
        art = art_dir(slug, n) / "scene1.svg"
        cards.append({"kicker": f"ตอนที่ {n}", "title": ep["title"], "subtitle": sub,
                      "art": str(art) if art.exists() else None})
    ending = "จบบริบูรณ์" if series["status"] == "completed" else "ตอนต่อไปมาใน Shorts — ไปโหวตเลือกทางกันได้เลย"
    cards.append({"kicker": series["title"], "title": "ขอบคุณที่ติดตาม", "subtitle": ending, "art": None})
    return cards


def compile_series(slug: str, numbers: list[int] | None = None) -> tuple[Path, list[tuple[float, str]]]:
    """Stitch released episodes into one 16:9 video with title cards. Returns (mp4, chapters)."""
    numbers = numbers or [e["number"] for e in released_episodes(slug)]
    if not numbers:
        raise StoryForgeError(f"{slug} has no released episodes to compile")
    MEDIA_DIR.mkdir(exist_ok=True)
    out = MEDIA_DIR / f"{slug}-full-ep{numbers[0]:02d}-{numbers[-1]:02d}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmpd = Path(tmp)
        cards = compilation_cards(slug, numbers)
        write_json(tmpd / "cards.json", cards)
        r = subprocess.run(["node", str(ROOT / "render" / "cards.mjs"), str(tmpd / "cards.json"), str(tmpd)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise StoryForgeError(f"cards failed: {(r.stderr or r.stdout).strip()[-500:]}")
        enc = ["-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"]

        def card_clip(i: int) -> Path:
            clip = tmpd / f"seg-card{i}.mp4"
            _ff_seg(["-loop", "1", "-t", str(CARD_SECONDS), "-i", str(tmpd / f"card{i}.png"), "-f", "lavfi", "-t",
                     str(CARD_SECONDS), "-i", "anullsrc=r=44100:cl=stereo", "-vf",
                     f"fade=in:st=0:d=0.5,fade=out:st={CARD_SECONDS - 0.5}:d=0.5", "-shortest", *enc, str(clip)])
            return clip

        decided = {d["episode"] for d in load_series(slug).get("decisions", []) if d.get("winner")}
        segments, chapters, clock = [card_clip(0)], [(0.0, load_series(slug)["title"])], float(CARD_SECONDS)
        for i, n in enumerate(numbers, start=1):
            ep_video = render(slug, n)  # uses committed voice clips, so no TTS quota is spent
            card = card_clip(i)
            body = tmpd / f"seg-ep{n}.mp4"
            # voting on this episode is over: drop its "comment A/B/C" end card; the next card shows the result
            trim = ["-t", f"{_seconds(ep_video) - END_CARD_SECONDS:.2f}"] if n in decided else []
            _ff_seg(["-i", str(ep_video), *trim, "-filter_complex",
                     "[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                     "boxblur=30:5,eq=brightness=-0.25[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0[v]",
                     "-map", "[v]", "-map", "0:a", *enc, str(body)])
            chapters.append((clock, f"ตอนที่ {n} — {load_episode(slug, n)['title']}"))
            clock += CARD_SECONDS + _seconds(body)
            segments += [card, body]
        segments.append(card_clip(len(numbers) + 1))
        lst = tmpd / "list.txt"
        lst.write_text("".join(f"file '{s}'\n" for s in segments))
        _ff_seg(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)])
    if out.stat().st_size > 95 * 1024 * 1024:  # keep under Windsor.ai's 100 MB upload limit
        smaller = out.with_name(out.stem + "-small.mp4")
        kbps = int(95 * 8 * 1024 / max(1.0, _seconds(out))) - 140
        _ff_seg(["-i", str(out), "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{max(kbps, 300)}k",
                 "-maxrate", f"{max(kbps, 300)}k", "-bufsize", f"{2 * max(kbps, 300)}k", "-c:a", "copy", str(smaller)])
        smaller.replace(out)
    return out, chapters


def upload_compilation(slug: str, numbers: list[int] | None = None, opener=None, push=True) -> str:
    """Build and upload a long-form compilation; record it in series.json."""
    series = load_series(slug)
    numbers = numbers or compile_due(slug) or [e["number"] for e in released_episodes(slug)]
    video, chapters = compile_series(slug, numbers)
    span = f"{numbers[0]}" if len(numbers) == 1 else f"{numbers[0]}–{numbers[-1]}"
    title = f"{series['title']} | รวมตอน {span} (เรื่องเต็ม)"
    chapter_lines = "\n".join(f"{_chapter_time(t)} {name}" for t, name in chapters)
    description = (f"{series['logline']}\n\nเรื่องที่ผู้ชมเป็นคนเลือกทางเดินเอง รวมทุกตอนไว้ในคลิปเดียว\n\n{chapter_lines}\n\n"
                   "ตอนใหม่และการโหวตอยู่ใน Shorts ของช่อง — คอมเมนต์ A, B หรือ C เพื่อเลือกทางต่อไป\n\n"
                   "เรื่องและภาพในคลิปนี้สร้างด้วย AI\n#เรื่องเล่า #เรื่องสั้น #เลือกเองได้")
    publish_at = next_upload_slot(slots=LONG_UPLOAD_SLOTS).isoformat()
    params = {"video_url": stage_file(video, f"{slug} full {span}", push=push), "title": title[:100],
              "description": description[:5000], "tags": ["interactive story", series["title"], "เรื่องเต็ม"],
              "category_id": "24", "made_for_kids": False, "privacy_status": "private", "publish_at": publish_at}
    result = windsor_action("upload_video", params, opener=opener)
    video_id = _find_key(result, "video_id")
    if not video_id:
        raise StoryForgeError(f"upload_video returned no video id: {str(result)[:300]}")
    series = load_series(slug)
    series.setdefault("compilations", []).append({"episodes": numbers, "video_id": video_id, "published_at": publish_at})
    save_series(series)
    return f"{slug} long-form {span} uploaded: https://www.youtube.com/watch?v={video_id} (public at {publish_at})"


# --------------------------------------------------------------------------- research + comments

RESEARCH_DIR = ROOT / "research"


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _save_research(name: str, body: str) -> Path:
    path = RESEARCH_DIR / f"{now().astimezone(BANGKOK).date().isoformat()}-{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(body.rstrip() + "\n", encoding="utf-8")
    return path


def analyze_episode(slug: str, number: int, opener=None) -> str:
    """Gemini watches the published episode; the analysis and lesson go into the episode file."""
    import insights

    ep = load_episode(slug, number)
    if not ep.get("youtube_video_id"):
        raise StoryForgeError(f"{slug} ep{number:02d} has no YouTube video yet")
    try:
        r = insights.analyze_video(f"https://www.youtube.com/watch?v={ep['youtube_video_id']}", ep.get("stats"), opener)
    except insights.InsightUnavailable as e:
        raise StoryForgeError(f"video analysis unavailable: {e}") from None
    ep["analysis"] = {"model": r["model"], "lesson": r["lesson"], "analyzed_at": now().isoformat(timespec="seconds"),
                      "stats_at_analysis": ep.get("stats")}
    write_json(episode_path(slug, number), ep)
    path = _save_research(f"{slug}-ep{number:02d}-analysis", f"# {slug} ep{number:02d}\n\n{r['analysis']}\n\n_model: {r['model']}_")
    return f"{_rel(path)}\nLESSON: {r['lesson'] or '(none)'}"


def analyze_url(url: str, opener=None) -> str:
    import insights

    try:
        r = insights.analyze_video(url, opener=opener)
    except insights.InsightUnavailable as e:
        raise StoryForgeError(f"video analysis unavailable: {e}") from None
    slug = re.sub(r"[^A-Za-z0-9_-]", "", url.rsplit("=", 1)[-1].rsplit("/", 1)[-1])[:20] or "video"
    path = _save_research(f"competitor-{slug}", f"# {url}\n\n{r['analysis']}\n\n_model: {r['model']}_")
    return f"{_rel(path)}\nLESSON: {r['lesson'] or '(none)'}"


def research_trends(scope: str, opener=None) -> str:
    import insights

    try:
        r = insights.trends(scope, opener)
    except insights.InsightUnavailable as e:
        raise StoryForgeError(f"trend search unavailable ({e}); research with your own web search instead") from None
    sources = "\n".join(f"- {s}" for s in r["sources"])
    path = _save_research("trends", f"# Trends — {scope}\n\n{r['report']}\n\n## Sources\n{sources}\n\n_model: {r['model']}_")
    return _rel(path)



# --- audience insights: where viewers leave, which episodes win likes and subscribers ---------------

RETENTION_FIELDS = ["elapsed_video_time_ratio", "audience_watch_ratio", "relative_retention_performance"]
INSIGHT_MIN_HOURS = 48       # first retention read about two days after release
INSIGHT_FINAL_DAYS = 7       # one more read once a week has passed, then the curve is kept as is
WEAK_RETENTION = float(os.environ.get("WEAK_RETENTION", "60"))  # average_view_percentage below this is weak


def scene_timeline(slug: str, number: int) -> tuple[list[float], float]:
    """Start second of each scene and the video's total length, as rendered (saved voice clips, no TTS)."""
    import audio
    series, ep = load_series(slug), load_episode(slug, number)
    voice = series.get("voice") or audio.default_voice()
    planned = [float(sc["duration_seconds"]) for sc in ep["scenes"]]
    lengths = []
    for i, sc in enumerate(ep["scenes"], 1):
        clip = saved_voice(slug, number, i, sc["narration"], voice)
        lengths.append(audio.duration(clip) if clip else None)
    seconds = audio.fit_scenes(planned, lengths)
    starts, t = [], 0.0
    for s in seconds:
        starts.append(round(t, 2))
        t += s
    return starts, round(t + END_CARD_SECONDS, 2)


def _scene_at(starts: list[float], second: float) -> int:
    return max([i for i, s in enumerate(starts, 1) if s <= second] or [1])


def fetch_retention(slug: str, number: int, opener=None) -> dict:
    """Read the episode's audience-retention curve from Windsor.ai and keep a compact summary in its file."""
    ep = load_episode(slug, number)
    vid, published = ep.get("youtube_video_id"), parse_ts(ep.get("published_at"))
    if not vid or not published:
        raise StoryForgeError(f"{slug} ep{number:02d} is not published")
    params = {"fields": ",".join(RETENTION_FIELDS), "select_accounts": YOUTUBE_ACCOUNT,
              "date_from": str(published.date()), "date_to": str(now().date()),
              "filter": json.dumps([["video", "eq", vid]])}
    body = _windsor("youtube", params, opener=opener)
    rows = body.get("data", []) if isinstance(body, dict) else body
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rows:
        x = round(_num(r.get("elapsed_video_time_ratio")), 2)
        a = acc[x]
        a[0] += _num(r.get("audience_watch_ratio")); a[1] += _num(r.get("relative_retention_performance")); a[2] += 1
    if not acc:
        raise StoryForgeError(f"no retention data yet for {slug} ep{number:02d}")
    curve = [(x, a[0] / a[2], a[1] / a[2]) for x, a in sorted(acc.items())]
    starts, total = scene_timeline(slug, number)

    def watch_at(sec):
        target = sec / total
        return min(curve, key=lambda c: abs(c[0] - target))[1]

    drops = []
    for (x0, w0, _), (x1, w1, _) in zip(curve, curve[1:]):
        if w0 > w1:
            sec = x1 * total
            scene = _scene_at(starts, sec)
            drops.append({"second": round(sec, 1), "lost": round(w0 - w1, 3),
                          "scene": scene if sec < total - END_CARD_SECONDS else "end card"})
    drops.sort(key=lambda d: -d["lost"])
    ep["retention"] = {
        "hold_3s": round(watch_at(3), 3), "hold_half": round(watch_at(total / 2), 3),
        "hold_end": round(curve[-1][1], 3),
        "relative": round(sum(c[2] for c in curve) / len(curve), 2),  # vs similar YouTube videos (0.5 = average)
        "biggest_drops": drops[:3],
        "curve": [[round(x, 2), round(w, 3)] for x, w, _ in curve[::max(1, len(curve) // 20)]],
        "fetched_at": now().isoformat(timespec="seconds"),
    }
    write_json(episode_path(slug, number), ep)
    return ep["retention"]


def _retention_due(ep: dict, at: datetime) -> bool:
    published = parse_ts(ep.get("published_at"))
    if not published or at - published < timedelta(hours=INSIGHT_MIN_HOURS):
        return False
    got = parse_ts((ep.get("retention") or {}).get("fetched_at"))
    final = published + timedelta(days=INSIGHT_FINAL_DAYS)
    return got is None or (got < final <= at)


def insights(opener=None) -> Path:
    """Refresh due retention curves, then write one compact Markdown digest for the showrunner."""
    at, rows, errors = now(), [], []
    for slug in all_slugs():
        for ep in released_episodes(slug):
            if _retention_due(ep, at):
                try:
                    ep["retention"] = fetch_retention(slug, ep["number"], opener=opener)
                except StoryForgeError as e:
                    errors.append(f"{slug} ep{ep['number']:02d}: {e}")
            st = ep.get("stats") or {}
            if st.get("views"):
                rows.append((slug, ep, st, ep.get("retention") or {}))
    lines = [f"# Audience insights {at.astimezone(BANGKOK).date()}", "",
             "views | avg% | hold 3s | hold end | likes/1k | subs | shares | biggest drop | episode", "---|---|---|---|---|---|---|---|---"]
    per_k = lambda st, k: round(1000 * st.get(k, 0) / st["views"], 1)
    for slug, ep, st, rt in sorted(rows, key=lambda r: -r[2].get("average_view_percentage", 0)):
        d = (rt.get("biggest_drops") or [{}])[0]
        where = f"{d['second']}s scene {d['scene']} (-{round(100 * d['lost'])}%)" if d else "-"
        hold = lambda k: f"{round(100 * rt[k])}%" if k in rt else "-"
        lines.append(f"{st['views']} | {st.get('average_view_percentage', 0)} | {hold('hold_3s')} | {hold('hold_end')} | "
                     f"{per_k(st, 'likes')} | {st.get('subscribers_gained', 0)} | {st.get('shares', 0)} | {where} | "
                     f"{slug} ep{ep['number']:02d}")
    weak = [f"{s} ep{e['number']:02d}" for s, e, st, _ in rows if st.get("average_view_percentage", 0) < WEAK_RETENTION]
    subs = sorted(rows, key=lambda r: -r[2].get("subscribers_gained", 0))[:3]
    lines += ["", f"Weak (avg% < {WEAK_RETENTION:g}): {', '.join(weak) or 'none'} -> run `analyze` on these.",
              "Most subscribers: " + (", ".join(f"{s} ep{e['number']:02d} (+{st.get('subscribers_gained', 0)})"
                                                for s, e, st, _ in subs if st.get("subscribers_gained")) or "none yet")]
    for slug, ep, st, rt in rows:
        d = (rt.get("biggest_drops") or [{}])[0]
        if isinstance(d.get("scene"), int):
            lines.append(f"- {slug} ep{ep['number']:02d} scene {d['scene']}: \"{ep['scenes'][d['scene'] - 1]['narration'][:70]}\"")
    if errors:
        lines += ["", "Not refreshed: " + "; ".join(errors)]
    return _save_research("insights", "\n".join(lines))


def episode_comments(slug: str, number: int, opener=None) -> list[dict]:
    """Comments on a published episode, newest first, with ids for reply_to_comment."""
    ep = load_episode(slug, number)
    vid = ep.get("youtube_video_id")
    if not vid:
        raise StoryForgeError(f"{slug} ep{number:02d} has no YouTube video yet")
    published = parse_ts(ep.get("published_at")) or now()
    rows = windsor_query(COMMENT_FIELDS, date_from=published.date(), date_to=now().date(), opener=opener)
    out = [{"id": r.get("comment_id"), "author": r.get("comment_author"), "text": r.get("comment_text"),
            "at": r.get("comment_published_at"), "vote": parse_choice(r.get("comment_text") or "")}
           for r in rows if r.get("comment_video_id") == vid]
    return sorted(out, key=lambda c: str(c["at"] or ""), reverse=True)


# --------------------------------------------------------------------------- free-AI work (saves Claude quota)

DRAFT_SYSTEM = """You are the head writer of an interactive Thai psychological-horror and mystery studio
making 60-120 second vertical YouTube Shorts. Viewers vote A, B or C in the comments for what happens next.
Rules: never contradict the story bible, a rule, a dead character or an earlier event; apply every item in
"learnings" (real audience data); if the audience chose an option, the episode follows directly from it;
a pilot introduces the world and the main character, then hooks the viewer. 6-12 scenes of 3-12 seconds,
60-120 seconds in total. Narration is natural spoken Thai in short sentences (a voice reads it; no symbols
or abbreviations). visual_prompt is English and describes each character with the same words every time,
taken from their appearance. The first scene hooks in under 3 seconds. End on a cliffhanger with exactly three
choices A, B, C leading in clearly different directions, each readable in two seconds. Original work only:
no gore, sexual content, self-harm instructions, real people or copyrighted characters; never reuse the
previous episode's structure or lines. Reply with JSON only."""


def draft_prompt(slug: str) -> tuple[str, int, dict | None]:
    series = load_series(slug)
    eps = load_episodes(slug)
    number = (eps[-1]["number"] + 1) if eps else 1
    decision = next((d for d in reversed(series.get("decisions", [])) if eps and d["episode"] == eps[-1]["number"]), None)
    continues = ({"episode": decision["episode"], "label": decision["winner"], "text": decision["winner_text"]}
                 if decision and decision.get("winner") else None)
    parts = [f"Series: {series['title']} ({series['genre']})", f"Premise: {series['logline']}",
             "Story bible:\n" + json.dumps(series["bible"], ensure_ascii=False, indent=1),
             "Characters:\n" + json.dumps(series["characters"], ensure_ascii=False, indent=1)]
    if eps:
        prev = eps[-1]
        parts.append(f"Previous episode {prev['number']} \"{prev['title']}\":\n" +
                     "\n".join(s["narration"] for s in prev["scenes"]))
    if continues:
        parts.append(f"The audience chose {continues['label']}: \"{continues['text']}\". Continue directly from it.")
    if not eps:
        parts.append("This is the pilot (episode 1).")
    parts.append(f"Write episode {number}. JSON shape: "
                 '{"title": "Thai", "scenes": [{"narration": "Thai", "visual_prompt": "English", "duration_seconds": 8}], '
                 '"choices": [{"label": "A", "text": "Thai"}, {"label": "B", "text": "Thai"}, {"label": "C", "text": "Thai"}], '
                 '"character_deaths": []}')
    return "\n\n".join(parts), number, continues


def draft_episode(slug: str, opener=None) -> str:
    """A free AI drafts the next episode; Claude then polishes it and runs the quality gate."""
    import llm

    if next_action(slug).split()[0] not in ("write",):
        raise StoryForgeError(f"{slug} does not need a new episode now ({next_action(slug)})")
    prompt, number, continues = draft_prompt(slug)

    def build(result: dict) -> dict:
        scenes = [{"narration": str(s.get("narration", "")).strip(), "visual_prompt": str(s.get("visual_prompt", "")).strip(),
                   "duration_seconds": float(s.get("duration_seconds") or 8)} for s in result.get("scenes") or []]
        total = sum(s["duration_seconds"] for s in scenes)
        if scenes and not 60 <= total <= 120:  # planned times only: render stretches scenes to the voice
            factor = (75 if total < 60 else 110) / total
            for s in scenes:
                s["duration_seconds"] = round(min(12.0, max(3.0, s["duration_seconds"] * factor)), 1)
        return {"number": number, "title": str(result.get("title", "")).strip(), "status": "draft",
                "continues_from": continues, "scenes": scenes,
                "choices": [{"label": str(c.get("label", "")).strip().upper(), "text": str(c.get("text", "")).strip()}
                            for c in result.get("choices") or []],
                "character_deaths": result.get("character_deaths") or [], "quality": None}

    def check(result) -> list[str]:
        if not isinstance(result, dict):
            return ["not an object"]
        try:
            return validate_episode(build(result), number)
        except (TypeError, ValueError, AttributeError) as e:
            return [f"bad shape: {e}"]

    try:
        result, model = llm.generate("write", DRAFT_SYSTEM, prompt, json_mode=True, validate=check, opener=opener)
    except llm.LLMUnavailable as e:
        raise StoryForgeError(f"no free AI could draft it ({e}); write it yourself") from None
    ep = build(result)
    ep["drafted_by"] = model
    write_json(episode_path(slug, number), ep)
    return f"{slug} ep{number:02d} drafted by {model}: polish the Thai, then run the quality gate"


def comment_digest(slug: str, number: int, opener=None) -> str:
    """A free AI groups an episode's comments and drafts replies; Claude decides what to post."""
    import llm

    comments = episode_comments(slug, number, opener=opener)
    if not comments:
        return f"{slug} ep{number:02d}: no comments yet"
    sample = comments[:150]
    prompt = ("Comments on a Thai interactive horror/mystery Short (newest first):\n" +
              "\n".join(f"[{c['id']}] {c['author']}: {c['text']}" for c in sample) +
              '\n\nReply as JSON: {"liked": ["..."], "confused": ["..."], "requests": ["..."], '
              '"spam_ids": ["comment ids that are spam, scams or abuse"], '
              '"replies": [{"comment_id": "...", "text": "short friendly Thai reply, no spoilers"}]} '
              "with at most 5 replies, chosen for the most-liked or most useful comments.")
    try:
        digest, model = llm.generate("digest", "You analyse YouTube comments for a Thai story channel.", prompt,
                                     json_mode=True, opener=opener,
                                     validate=lambda r: [] if isinstance(r, dict) and "replies" in r else ["missing replies"])
    except llm.LLMUnavailable as e:
        raise StoryForgeError(f"no free AI could digest the comments ({e}); read them with `comments`") from None
    path = _save_research(f"{slug}-ep{number:02d}-comments", "```json\n" + json.dumps(
        {"model": model, "comments": len(comments), **digest}, ensure_ascii=False, indent=2) + "\n```")
    return f"{_rel(path)} ({len(comments)} comments, {model})"


def trend_feed(opener=None) -> str:
    """Collect free trend feeds, filter in Python, and ask a free AI for 10 series ideas."""
    import llm
    import trends

    data = trends.collect(opener)
    top = [i for i in data["items"] if i["score"] > 0][:30] or data["items"][:30]
    feed_path = _save_research("trend-feed", "```json\n" + json.dumps(
        {k: v for k, v in data.items() if k != "items"} | {"top": top}, ensure_ascii=False, indent=1) + "\n```")
    titles = [load_series(s)["title"] for s in all_slugs()]
    try:
        ideas, model = llm.generate("digest", trends.IDEAS_SYSTEM, trends.ideas_prompt(top, titles), json_mode=True,
                                    validate=trends.validate_ideas, opener=opener)
    except llm.LLMUnavailable as e:
        return f"{_rel(feed_path)} ({data['unique']} topics; no free AI for ideas: {e})"
    lines = [f"# Trend ideas — {model}", ""] + [
        f"## {i['title']}\n{i['logline_th']}\n- inspired by: {i.get('inspired_by', '')}\n- why now: {i.get('why_now', '')}\n"
        f"- hook: {i.get('hook_th', '')}\n" for i in ideas["ideas"]]
    ideas_path = _save_research("trend-ideas", "\n".join(lines))
    errors = f"; feed errors: {', '.join(data['errors'])}" if data["errors"] else ""
    return f"{_rel(feed_path)} ({data['collected']} items, {data['unique']} unique)\n{_rel(ideas_path)}{errors}"


def health(opener=None) -> list[tuple[str, str]]:
    """Which services work right now (cheap calls only; nothing is generated)."""
    import audio
    import llm

    def probe(url, headers=None):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "storyforge", **(headers or {})})
            with (opener or urllib.request.urlopen)(req, timeout=30) as r:
                return f"ok ({r.status})"
        except urllib.error.HTTPError as e:
            return f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return f"unreachable ({type(e).__name__})"

    rows = [("windsor", "ok" if os.environ.get("WINDSOR_API_KEY") else "no WINDSOR_API_KEY")]
    gem = os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_TTS")
    rows.append(("gemini", probe("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
                                 {"X-Goog-Api-Key": gem}) if gem else "no key"))
    rows.append(("groq", probe("https://api.groq.com/openai/v1/models", {"Authorization": "Bearer proxy-injected"})))
    rows.append(("openrouter", probe("https://openrouter.ai/api/v1/key", {"Authorization": "Bearer proxy-injected"})))
    rows.append(("google-trends rss", probe("https://trends.google.com/trending/rss?geo=TH")))
    rows.append(("tts order", ", ".join(audio.tts_providers()) or "none (captions + music only)"))
    rows.append(("text-AI providers", ", ".join(llm.enabled_providers())))
    rows.append(("github remote", "ok" if _git("remote", "get-url", "origin") else "missing"))
    return rows


# --------------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="storyforge", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("windsor-check", help="test the Windsor.ai connection (last 7 days of views)")
    sub.add_parser("sync", help="pull stats + comment votes for published episodes from Windsor.ai")
    sub.add_parser("close-votes", help="close voting windows that have ended and record the winners")
    sub.add_parser("status", help="what every series needs next")
    sub.add_parser("report", help="channel report JSON for the showrunner")
    sub.add_parser("validate", help="check every series and episode file")
    m = sub.add_parser("manifest", help="render manifest JSON for one episode")
    m.add_argument("slug")
    m.add_argument("number", type=int)
    pub = sub.add_parser("publish", help="mark an approved episode as uploaded to YouTube")
    pub.add_argument("slug")
    pub.add_argument("number", type=int)
    pub.add_argument("video_id")
    pub.add_argument("--at", help="publish time, ISO 8601 (default: now)")
    for name, help_ in (("render", "render an episode to media/<slug>-epNN.mp4"),
                        ("stage-video", "push the rendered MP4 to the videos branch and print its public URL"),
                        ("frames", "frame sheets of the rendered video for the visual review (media/review/)"),
                        ("upload-info", "JSON parameters for Windsor.ai's youtube upload_video action"),
                        ("upload", "render if needed, stage, upload to YouTube via Windsor.ai and mark published")):
        c = sub.add_parser(name, help=help_)
        c.add_argument("slug")
        c.add_argument("number", type=int)
    for name, help_ in (("analyze", "Gemini watches a published episode: what works, what does not, one lesson"),
                        ("comments", "comments on a published episode with ids, newest first")):
        c = sub.add_parser(name, help=help_)
        c.add_argument("slug")
        c.add_argument("number", type=int)
    for name, help_ in (("compile", "build the long-form 16:9 compilation of a series' released episodes"),
                        ("upload-long", "build and upload the long-form compilation (due episodes, else all)")):
        c = sub.add_parser(name, help=help_)
        c.add_argument("slug")
    sub.add_parser("insights", help="retention curves + likes/subscribers per episode -> research/<date>-insights.md")
    rt = sub.add_parser("retention", help="read one released episode's audience-retention curve")
    rt.add_argument("slug")
    rt.add_argument("number", type=int)
    au = sub.add_parser("analyze-url", help="Gemini analyses any public YouTube video (e.g. a competitor's hit)")
    au.add_argument("url")
    tr = sub.add_parser("trends", help="search what story videos are trending (needs Gemini search; paid tier)")
    tr.add_argument("--scope", default="Thailand and worldwide")
    dr = sub.add_parser("draft", help="a free AI drafts the next episode of a series (then Claude polishes it)")
    dr.add_argument("slug")
    cd = sub.add_parser("comment-digest", help="a free AI groups an episode's comments and drafts replies")
    cd.add_argument("slug")
    cd.add_argument("number", type=int)
    sub.add_parser("trend-feed", help="free trend feeds -> filtered in Python -> 10 ideas from a free AI")
    sub.add_parser("health", help="which services work right now")
    act = sub.add_parser("action", help="run a Windsor.ai YouTube write action, e.g. reply_to_comment")
    sub.choices["upload"].add_argument("--now", action="store_true",
                                        help="publish immediately as public instead of at the next release slot")
    act.add_argument("name")
    act.add_argument("params", help="JSON object matching the action's schema")
    args = p.parse_args(argv)

    try:
        if args.cmd == "windsor-check":
            rows = windsor_query(["video", "views"], date_preset="last_7d")
            totals = defaultdict(int)
            for r in rows:
                totals[r.get("video")] += int(_num(r.get("views")))
            print(f"Connected. {len(totals)} video(s) in the last 7 days.")
            for vid, views in sorted(totals.items(), key=lambda x: -x[1])[:20]:
                print(f"  {vid}: {views} views")
        elif args.cmd == "sync":
            print("\n".join(sync()))
        elif args.cmd == "close-votes":
            print("\n".join(close_due_votes()) or "votes: nothing to close")
        elif args.cmd == "status":
            today = now().astimezone(BANGKOK).date()
            ready = sum(1 for s in all_slugs() for e in load_episodes(s) if e["status"] == "approved")
            print(f"today {today}: {releases_on(today)}/{DAILY_MIN_UPLOADS} Shorts released or scheduled; "
                  f"{ready} approved waiting; {sum(1 for s in all_slugs() if load_series(s)['status'] == 'active')}"
                  f"/{MAX_ACTIVE_SERIES} active series")
            for slug in all_slugs():
                due = compile_due(slug)
                extra = f" | long-form due (eps {due[0]}-{due[-1]}): upload-long {slug}" if due else ""
                print(f"{slug}: {next_action(slug)}{extra}")
        elif args.cmd == "report":
            print(json.dumps(channel_report(), ensure_ascii=False, indent=2))
        elif args.cmd == "validate":
            problems = validate_all()
            for where, errs in problems.items():
                for e in errs:
                    print(f"{where}: {e}")
            if problems:
                return 1
            print("all files valid")
        elif args.cmd == "manifest":
            print(json.dumps(build_manifest(args.slug, args.number), ensure_ascii=False, indent=2))
        elif args.cmd == "publish":
            print(publish(args.slug, args.number, args.video_id, args.at))
        elif args.cmd == "render":
            print(f"rendered {_rel(render(args.slug, args.number))}")
        elif args.cmd == "stage-video":
            print(stage_video(args.slug, args.number))
        elif args.cmd == "frames":
            problems = art_problems(args.slug, args.number)
            if problems:
                raise StoryForgeError("art check failed: " + "; ".join(problems))
            print("\n".join(_rel(p) for p in frame_sheets(args.slug, args.number)))
        elif args.cmd == "upload-info":
            print(json.dumps(upload_info(args.slug, args.number), ensure_ascii=False, indent=2))
        elif args.cmd == "upload":
            print(upload(args.slug, args.number, now_=args.now))
        elif args.cmd == "compile":
            path, chapters = compile_series(args.slug)
            print(_rel(path))
            print("\n".join(f"{_chapter_time(s)} {n}" for s, n in chapters))
        elif args.cmd == "upload-long":
            print(upload_compilation(args.slug))
        elif args.cmd == "analyze":
            print(analyze_episode(args.slug, args.number))
        elif args.cmd == "insights":
            print(_rel(insights()))
        elif args.cmd == "retention":
            print(json.dumps(fetch_retention(args.slug, args.number), ensure_ascii=False, indent=2))
        elif args.cmd == "analyze-url":
            print(analyze_url(args.url))
        elif args.cmd == "trends":
            print(research_trends(args.scope))
        elif args.cmd == "comments":
            print(json.dumps(episode_comments(args.slug, args.number), ensure_ascii=False, indent=2))
        elif args.cmd == "draft":
            print(draft_episode(args.slug))
        elif args.cmd == "comment-digest":
            print(comment_digest(args.slug, args.number))
        elif args.cmd == "trend-feed":
            print(trend_feed())
        elif args.cmd == "health":
            for name, state in health():
                print(f"{name:18s} {state}")
        elif args.cmd == "action":
            print(json.dumps(windsor_action(args.name, json.loads(args.params)), ensure_ascii=False, indent=2))
    except StoryForgeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
