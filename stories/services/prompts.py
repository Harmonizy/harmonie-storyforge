"""Builds the AI Story Director prompt for the next episode from stored story memory.

The AI call itself is not wired up yet; this module only produces the prompt text so
it can be reviewed and tested without spending API credits.
"""
import json

from stories.models import Series


SYSTEM_PROMPT = (
    "You are the head writer of an interactive psychological-horror and mystery studio. "
    "Every episode must be original, advance the plot, respect the story bible and character "
    "details, and follow the audience's chosen option. Avoid gore, real people and copyrighted "
    "characters. Keep each episode distinct; never reuse the previous episode's structure."
)


def build_next_episode_prompt(series: Series) -> str:
    characters = [
        {"name": c.name, "personality": c.personality, "appearance": c.appearance, "alive": c.is_alive}
        for c in series.characters.all()
    ]
    last = series.latest_episode()
    decisions = series.story_state.get("decisions", [])
    last_decision = decisions[-1] if decisions else None

    parts = [
        f"You are the story director of the interactive series \"{series.title}\" ({series.get_genre_display()}).",
        f"Premise: {series.logline}",
        "Story bible (must not be contradicted; apply every item in \"learnings\", they come from real audience data):",
        json.dumps(series.story_bible, ensure_ascii=False, indent=2),
        "Characters:",
        json.dumps(characters, ensure_ascii=False, indent=2),
    ]
    if last:
        parts += [f"Previous episode EP.{last.number:02d} \"{last.title}\" script:", last.script]
    if last_decision and last_decision["winner"]:
        parts.append(
            f"The audience chose {last_decision['winner']}. \"{last_decision['winner_text']}\". "
            "The next episode must follow directly from this choice."
        )
    if not last:
        parts.append("This is the pilot (episode 1): introduce the world and the main character, then hook the viewer.")
    parts.append(
        "Write the next episode as a 60-120 second vertical short. Narration is in Thai; "
        "visual_prompt is in English for an image model and must describe characters the same "
        "way every time. Use 6-12 scenes. End on a cliffhanger with exactly three choices "
        "labelled A, B and C, each leading to a clearly different direction."
    )
    return "\n\n".join(parts)
