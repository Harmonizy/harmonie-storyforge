# HARMONIE StoryForge: rules for making clips

These are the owner's standing decisions. Apply them to every clip, every series, unless the owner says otherwise.

## Art style: pixel art, always
- Every clip uses the approved house style in `stories/services/visual_style.py` (`PIXEL_ART_STYLE`): 16-bit pixel art like a retro console game, side view, crisp hard-edged pixels, a limited ~32-colour palette (deep night blues + one accent colour, blood red by default), moody light from one strong source.
- Reference clip the owner approved: "ประตูบานที่ 13 EP.1", https://www.youtube.com/watch?v=NPIxPaf8DoQ. Its exact prompt is `REFERENCE_CLIP["prompt"]`. New clips should look like it.
- Render with `VIDEO_SETTINGS` (MiniMax H3, 768p, 9:16). Build each scene's prompt with `build_scene_video_request()`, which adds the style and the no-humans line.
- A series may change the palette or mood through `story_bible["visual_style"]`, but it stays pixel art.

## No humans on screen
- No person ever appears in a frame or moves the plot: no people, faces, hands, silhouettes, crowds, human shadows.
- People may be mentioned in narration, dialogue and descriptions (an owner who left, the townsfolk).
- The cast is animals, creatures, robots, living objects or spirits (`Character.kind`). Vote choices are actions the cast takes.

## Before publishing
- Look at frames of the finished clip and check that no human shows up.
- YouTube visibility (public, unlisted or private) is the owner's call: ask every time, and show the draft (title, description, choices) before posting.
- Narration is in Thai. Scene `visual` text is in English.
