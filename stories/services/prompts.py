"""Builds the AI Story Director prompt for the next episode from stored story memory.

The AI call itself is not wired up yet; this module only produces the prompt text so
it can be reviewed and tested without spending API credits.
"""
import json

from stories.models import Series
from stories.services.visual_style import style_brief


def build_next_episode_prompt(series: Series) -> str:
    characters = [
        {
            "name": c.name,
            "kind": c.get_kind_display(),
            "personality": c.personality,
            "appearance": c.appearance,
            "alive": c.is_alive,
        }
        for c in series.characters.all()
    ]
    last = series.latest_episode()
    decisions = series.story_state.get("decisions", [])
    last_decision = decisions[-1] if decisions else None

    parts = [
        f"You are the story director of the interactive series \"{series.title}\" ({series.get_genre_display()}).",
        f"Premise: {series.logline}",
        "Story bible (must not be contradicted):",
        json.dumps(series.story_bible, ensure_ascii=False, indent=2),
        "Characters:",
        json.dumps(characters, ensure_ascii=False, indent=2),
        style_brief(series),
    ]
    if last:
        parts += [f"Previous episode EP.{last.number:02d} \"{last.title}\" script:", last.script]
    if last_decision and last_decision["winner"]:
        parts.append(
            f"The audience chose {last_decision['winner']}. \"{last_decision['winner_text']}\". "
            "The next episode must follow directly from this choice."
        )
    parts.append(
        "Write the next episode as a 60-120 second vertical pixel-art short. "
        "Narration is in Thai. Each scene's visual is one English sentence describing a single "
        "pixel-art frame: setting, which characters appear and what they do. Never put a human "
        "in a visual, not even in the background. Narration may mention people, but every "
        "action and decision that moves the plot belongs to the non-human cast. "
        "End with exactly three choices labelled A, B and C, each an action the cast takes. "
        "Return JSON with keys: "
        "title, scenes (list of {narration, visual}), choices (list of {label, text})."
    )
    return "\n\n".join(parts)
