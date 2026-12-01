"""Render manifest: the JSON a Remotion composition reads to build the video."""
from stories.models import Episode

WIDTH, HEIGHT, FPS = 1080, 1920, 12


def build_manifest(episode: Episode) -> dict:
    scenes = []
    start = 0
    for s in episode.scenes.all():
        frames = round(s.duration_seconds * FPS)
        scenes.append({
            "order": s.order,
            "narration": s.narration,
            "visual_prompt": s.visual_prompt,
            "start_frame": start,
            "duration_frames": frames,
        })
        start += frames
    choices_frames = 5 * FPS  # end card showing the choices
    return {
        "series": episode.series.title,
        "series_slug": episode.series.slug,
        "episode": episode.number,
        "title": episode.title,
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "duration_frames": start + choices_frames,
        "scenes": scenes,
        "choices": [{"label": c.label, "text": c.text} for c in episode.choices.all()],
        "characters": [
            {"name": c.name, "appearance": c.appearance} for c in episode.series.characters.all()
        ],
    }
