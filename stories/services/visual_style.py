"""House visual style for every StoryForge clip: pixel art, and no humans on screen.

Every series uses the same base look so the channel stays recognisable. A series may
adjust the look through ``story_bible["visual_style"]`` (palette, camera, mood ...),
but the no-humans rule is not configurable: the cast is always animals, creatures,
robots or living objects.

The story may still talk about people (an owner who left, the townsfolk, the viewer).
What the rule forbids is a human appearing on screen or driving the plot.
"""
import re

# The channel's approved look, tuned to the reference clip below (owner-approved
# 2026-12-08: "use this art style for every clip"). Change it only on the owner's say-so.
PIXEL_ART_STYLE = {
    "medium": "16-bit pixel art, like a retro console game scene",
    "palette": (
        "limited palette of about 32 colours: deep night blues and shadows with one strong "
        "accent colour (blood red by default), consistent across every scene of a series"
    ),
    "lighting": (
        "moody low-key lighting from one strong source (a lamp, a window, a glowing object), "
        "long hard-edged light shapes on walls and floor, flickering light"
    ),
    "pixels": "crisp hard-edged square pixels, no anti-aliasing, no blur, no smooth gradients",
    "canvas": "drawn on a 180x320 pixel canvas, scaled up 6x with nearest-neighbour to 1080x1920 (9:16)",
    "camera": "side view, like a 2D game room, readable sprite silhouettes",
    "animation": "simple sprite animation, parallax shadows and background layers",
}

# How clips are rendered (text-to-video). These produced the approved reference clip.
VIDEO_SETTINGS = {"model": "minimax-h3", "resolution": "768p", "aspect_ratio": "9:16"}

# The clip the owner approved as the house style. Compare new clips against it.
REFERENCE_CLIP = {
    "title": "ประตูบานที่ 13 EP.1",
    "youtube_video_id": "NPIxPaf8DoQ",
    **VIDEO_SETTINGS,
    "prompt": (
        "16-bit pixel art scene, vertical 9:16, like a retro console horror game. Midnight in a "
        "small dark apartment, side view. A small grey cat sprite with a red collar wakes up on "
        "an empty, unmade bed (its owner is gone, nobody else is in the room). On the bare wall "
        "a new wooden door slowly pixel-fades into existence, a brass plate reading 13, red "
        "light leaking from its edges. The cat's fur stands up, it creeps closer, ears flat, and "
        "the doorknob slowly turns by itself. Crisp hard-edged pixels, limited 32-colour palette "
        "of deep blues and blood red, no anti-aliasing, simple sprite animation, parallax "
        "shadows, flickering lamp. Ambient sound: clock ticking, low hum, a creak. No humans "
        "anywhere, no people, no faces, no hands, no silhouettes."
    ),
}

NO_HUMANS_RULE = (
    "No human ever appears on screen or moves the story forward. The narration and the "
    "characters may mention or talk about people (an owner who left, the townsfolk), but "
    "people stay off screen: no people, faces, hands, body parts, silhouettes, crowds, "
    "mannequins, or human shadows and reflections in any frame. Every character who acts, "
    "decides or is shown is an animal, a creature, a robot or a living object. Show people "
    "only through what they left behind: empty rooms, objects, sounds."
)

NEGATIVE_PROMPT = (
    "human, person, people, man, woman, boy, girl, child, baby, face, hands, fingers, crowd, "
    "silhouette of a person, mannequin, photorealistic, photo, 3d render, smooth shading, "
    "blur, anti-aliasing, gradient, text, watermark, logo"
)

# English words that put a person on screen. Visual descriptions are written in English
# (image models read English best), so English is what is checked. Thai narration is
# not checked: words like "ทุกคน" addressing the viewer are fine in the voiceover.
# Body words such as "face" or "hand" are left out on purpose: a cat's face or a
# clock's hand is fine. The negative prompt still steers the image model away from them.
_HUMAN_TERMS = [
    "human", "humans", "person", "persons", "people", "man", "men", "woman", "women",
    "boy", "boys", "girl", "girls", "child", "children", "kid", "kids", "baby", "babies",
    "guy", "guys", "lady", "ladies", "gentleman", "teen", "teenager", "adult", "adults",
    "crowd", "crowds", "humanoid", "mannequin", "mannequins", "zombie", "zombies",
]
_HUMAN_RE = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in sorted(_HUMAN_TERMS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def find_human_terms(text: str) -> list[str]:
    """Return the human-related words found in ``text`` (lowercase, in order, no repeats)."""
    found = []
    for match in _HUMAN_RE.finditer(text or ""):
        word = match.group(1).lower()
        if word not in found:
            found.append(word)
    return found


def series_style(series) -> dict:
    """The base pixel-art style with this series' overrides from its story bible."""
    overrides = (series.story_bible or {}).get("visual_style") or {}
    return {**PIXEL_ART_STYLE, **overrides}


def style_brief(series) -> str:
    """Plain-text style block for the story director prompt."""
    lines = [f"- {key}: {value}" for key, value in series_style(series).items()]
    return "Visual style (pixel art):\n" + "\n".join(lines) + f"\n- cast rule: {NO_HUMANS_RULE}"


def build_scene_image_prompt(series, visual: str) -> dict:
    """Turn one scene's ``visual`` description into a prompt for the image model.

    Raises ``ValueError`` if the description puts a person on screen, so a bad scene is
    caught before any image credits are spent.
    """
    humans = find_human_terms(visual)
    if humans:
        raise ValueError(f"Scene shows humans ({', '.join(humans)}): {visual!r}")
    style = series_style(series)
    prompt = ", ".join([visual.strip().rstrip("."), *style.values(), "no humans"])
    return {"prompt": prompt, "negative_prompt": NEGATIVE_PROMPT}


def build_scene_video_request(series, visual: str, sound: str = "") -> dict:
    """Text-to-video request for one scene, in the same shape as the reference clip.

    Raises ``ValueError`` if the description puts a person on screen.
    """
    humans = find_human_terms(visual)
    if humans:
        raise ValueError(f"Scene shows humans ({', '.join(humans)}): {visual!r}")
    style = series_style(series)
    parts = [visual.strip().rstrip(".") + "."]
    parts.append(", ".join(style.values()) + ".")
    if sound:
        parts.append(f"Ambient sound: {sound.strip().rstrip('.')}.")
    parts.append("No humans anywhere, no people, no faces, no hands, no silhouettes.")
    return {"prompt": " ".join(parts), **VIDEO_SETTINGS}


def check_scenes(scenes: list[dict]) -> list[str]:
    """Problems in an AI-written episode's scenes, for the human reviewer. Empty if fine."""
    problems = []
    for i, scene in enumerate(scenes, start=1):
        humans = find_human_terms(scene.get("visual", ""))
        if humans:
            problems.append(f"Scene {i}: visual shows humans ({', '.join(humans)})")
    return problems
