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
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERIES_DIR = ROOT / "series"

WINDSOR_URL = "https://connectors.windsor.ai"
VOTING_WINDOW_HOURS = int(os.environ.get("VOTING_WINDOW_HOURS", "48"))
MIN_VOTES = int(os.environ.get("MIN_VOTES", "10"))
QUALITY_MIN_SCORE = int(os.environ.get("QUALITY_MIN_SCORE", "7"))
MAX_ACTIVE_SERIES = int(os.environ.get("MAX_ACTIVE_SERIES", "3"))
WINDSOR_TIMEOUT = int(os.environ.get("WINDSOR_TIMEOUT_SECONDS", "600"))  # first pulls of a range can be slow
# Windsor.ai trial plans only return the last 30 days; raise this after upgrading.
SYNC_DAYS = int(os.environ.get("WINDSOR_HISTORY_DAYS", "30"))

SERIES_STATUSES = {"active", "paused", "completed"}
EPISODE_STATUSES = ["draft", "approved", "published", "closed"]
GENRES = {"HORROR", "MYSTERY", "SCIFI", "COMEDY", "FANTASY"}
SCORE_KEYS = ["originality", "consistency", "hook", "thai_quality"]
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


def quality_passes(review: dict | None) -> bool:
    if not review or review.get("approved") is not True:
        return False
    scores = review.get("scores") or {}
    try:
        return all(int(scores[k]) >= QUALITY_MIN_SCORE for k in SCORE_KEYS)
    except (KeyError, TypeError, ValueError):
        return False


def validate_episode(ep: dict, expected_number: int | None = None) -> list[str]:
    errors = []
    if expected_number is not None and ep.get("number") != expected_number:
        errors.append(f"number is {ep.get('number')}, file name says {expected_number}")
    if not str(ep.get("title", "")).strip():
        errors.append("missing title")
    if ep.get("status") not in EPISODE_STATUSES:
        errors.append(f"status must be one of {EPISODE_STATUSES}")

    scenes = ep.get("scenes") or []
    if not 6 <= len(scenes) <= 12:
        errors.append(f"needs 6-12 scenes, has {len(scenes)}")
    total = 0.0
    for i, sc in enumerate(scenes, 1):
        if not str(sc.get("narration", "")).strip():
            errors.append(f"scene {i}: empty narration")
        if not str(sc.get("visual_prompt", "")).strip():
            errors.append(f"scene {i}: empty visual_prompt")
        d = sc.get("duration_seconds")
        if not isinstance(d, (int, float)) or not 3 <= d <= 12:
            errors.append(f"scene {i}: duration_seconds must be 3-12")
        else:
            total += d
    if scenes and not 60 <= total <= 120:
        errors.append(f"total duration {total:g}s, must be 60-120s")

    choices = ep.get("choices") or []
    labels = sorted(str(c.get("label", "")).strip().upper() for c in choices)
    if labels != ["A", "B", "C"]:
        errors.append(f"choices must be exactly A, B, C (got {labels})")
    texts = [str(c.get("text", "")).strip() for c in choices]
    if any(not t for t in texts):
        errors.append("every choice needs text")
    elif len(set(texts)) != len(texts):
        errors.append("choices must be different")

    if ep.get("status") in ("approved", "published", "closed") and not quality_passes(ep.get("quality")):
        errors.append(f"status '{ep.get('status')}' needs a passing quality review (all scores >= {QUALITY_MIN_SCORE})")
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
        if ep["status"] == "published":
            ep["votes"] = tally(comments.get(vid, []), voting_closes_at(ep))
        write_json(episode_path(slug, ep["number"]), ep)
        report.append(f"sync: {slug} ep{ep['number']:02d} views={ep.get('stats', {}).get('views', 0)} "
                      f"votes={ep.get('votes', {}).get('total', '-')}")
    return report


def voting_closes_at(ep: dict) -> datetime | None:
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
    if last["status"] == "published":
        return f"wait: voting on ep{n:02d} closes {voting_closes_at(last).isoformat(timespec='minutes')}"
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
                       "start_frame": start, "duration_frames": frames})
        start += frames
    return {
        "series": series["title"], "series_slug": slug, "genre": series["genre"],
        "episode": number, "title": ep["title"],
        "width": WIDTH, "height": HEIGHT, "fps": FPS, "duration_frames": start + 5 * FPS,
        "scenes": scenes, "choices": ep["choices"],
        "characters": [{"name": c["name"], "appearance": c["appearance"]} for c in series["characters"]],
        "visual_style": series["bible"].get("visual_style", ""),
    }


def publish(slug: str, number: int, video_id: str, published_at: str | None = None) -> str:
    path = episode_path(slug, number)
    ep = load_episode(slug, number)
    if ep["status"] != "approved":
        raise StoryForgeError(f"ep{number:02d} is '{ep['status']}', only an approved episode can be published")
    ep.update(status="published", youtube_video_id=video_id,
              published_at=published_at or now().isoformat(timespec="seconds"))
    write_json(path, ep)
    return f"{slug} ep{number:02d} published as {video_id}; voting closes {voting_closes_at(ep).isoformat(timespec='minutes')}"


# --------------------------------------------------------------------------- video + upload

BANGKOK = timezone(timedelta(hours=7))
# Daily public release times, Bangkok time (comma-separated HH:MM).
UPLOAD_SLOTS = [s.strip() for s in os.environ.get("UPLOAD_SLOTS", "18:00").split(",") if s.strip()]
VIDEOS_BRANCH = os.environ.get("VIDEOS_BRANCH", "videos")
MEDIA_DIR = ROOT / "media"


def art_dir(slug: str, number: int) -> Path:
    return SERIES_DIR / slug / "art" / f"ep{number:02d}"


def missing_art(slug: str, ep: dict) -> list[str]:
    d = art_dir(slug, ep["number"])
    return [f"scene{i}.svg" for i in range(1, len(ep.get("scenes") or []) + 1) if not (d / f"scene{i}.svg").exists()]


def video_path(slug: str, number: int) -> Path:
    return MEDIA_DIR / f"{slug}-ep{number:02d}.mp4"


END_CARD_SECONDS = 5


def prepare_audio(slug: str, number: int, manifest: dict, work: Path) -> dict:
    """Add voice-over (if GOOGLE_TTS_API_KEY is set) and music to a manifest.

    Scenes are stretched so each voice clip fits; the mixed track's path goes in "audio".
    """
    import audio

    series = load_series(slug)
    voice = series.get("voice") or audio.default_voice()
    planned = [s["duration_frames"] / manifest["fps"] for s in manifest["scenes"]]
    clips: list[Path | None] = [None] * len(planned)
    if audio.tts_configured():
        cache = MEDIA_DIR / "tts"
        try:
            for i, s in enumerate(manifest["scenes"]):
                path = audio.tts_cache_path(cache, s["narration"], voice)
                clips[i] = audio.synthesize(s["narration"], path, voice)
        except audio.AudioError as e:
            raise StoryForgeError(f"voice-over failed: {e}") from None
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


def stage_video(slug: str, number: int, push=True) -> str:
    """Publish the rendered MP4 at a public URL that Windsor.ai's upload_video can download.

    The file goes to the VIDEOS_BRANCH branch as a single-commit branch that is replaced
    every time, so old videos do not pile up in the repository. Needs a public repository.
    """
    src = video_path(slug, number)
    if not src.exists():
        raise StoryForgeError(f"no video media/{src.name}; run `storyforge.py render {slug} {number}` first")
    if src.stat().st_size > 100 * 1024 * 1024:
        raise StoryForgeError("video is over 100 MB, the Windsor.ai upload limit")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy2(src, Path(tmp) / src.name)
        _git("init", "-q", cwd=tmp)
        _git("-c", "user.name=StoryForge", "-c", "user.email=storyforge@users.noreply.github.com",
             "commit", "-q", "--allow-empty", "-m", "placeholder", cwd=tmp)
        _git("add", src.name, cwd=tmp)
        _git("-c", "user.name=StoryForge", "-c", "user.email=storyforge@users.noreply.github.com",
             "commit", "-q", "--amend", "-m", f"Video for {slug} ep{number:02d}", cwd=tmp)
        sha = _git("rev-parse", "HEAD", cwd=tmp)
        if push:
            _git("push", "-q", "--force", _git("remote", "get-url", "origin"), f"HEAD:refs/heads/{VIDEOS_BRANCH}", cwd=tmp)
    return f"https://raw.githubusercontent.com/{github_repo()}/{sha}/{src.name}"


def next_upload_slot(at: datetime | None = None) -> datetime:
    """The next UPLOAD_SLOTS time (Bangkok) at least an hour away that no episode already uses."""
    at = (at or now()).astimezone(BANGKOK)
    taken = {parse_ts(e.get("published_at")) for s in all_slugs() for e in load_episodes(s) if e.get("published_at")}
    day = at.date()
    for _ in range(30):
        for hhmm in sorted(UPLOAD_SLOTS):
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
    choices = "\n".join(f"{c['label']} – {c['text']}" for c in ep["choices"])
    title = f"{series['title']} EP.{number:02d} | {ep['title']}"
    if len(title) > 90:
        title = title[:89] + "…"
    description = (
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


def upload(slug: str, number: int, opener=None, push=True) -> str:
    """Render (if needed), stage, upload via Windsor.ai and mark the episode published."""
    if not video_path(slug, number).exists():
        render(slug, number)
    params = upload_info(slug, number)
    params["video_url"] = stage_video(slug, number, push=push)
    result = windsor_action("upload_video", params, opener=opener)
    video_id = _find_key(result, "video_id")
    if not video_id:
        raise StoryForgeError(f"upload_video returned no video id: {str(result)[:300]}")
    publish(slug, number, video_id, params["publish_at"])
    return f"{slug} ep{number:02d} uploaded: https://www.youtube.com/watch?v={video_id} (public at {params['publish_at']})"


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
                        ("upload-info", "JSON parameters for Windsor.ai's youtube upload_video action"),
                        ("upload", "render if needed, stage, upload to YouTube via Windsor.ai and mark published")):
        c = sub.add_parser(name, help=help_)
        c.add_argument("slug")
        c.add_argument("number", type=int)
    act = sub.add_parser("action", help="run a Windsor.ai YouTube write action, e.g. reply_to_comment")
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
            for slug in all_slugs():
                print(f"{slug}: {next_action(slug)}")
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
            print(f"rendered {render(args.slug, args.number).relative_to(ROOT)}")
        elif args.cmd == "stage-video":
            print(stage_video(args.slug, args.number))
        elif args.cmd == "upload-info":
            print(json.dumps(upload_info(args.slug, args.number), ensure_ascii=False, indent=2))
        elif args.cmd == "upload":
            print(upload(args.slug, args.number))
        elif args.cmd == "action":
            print(json.dumps(windsor_action(args.name, json.loads(args.params)), ensure_ascii=False, indent=2))
    except StoryForgeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
