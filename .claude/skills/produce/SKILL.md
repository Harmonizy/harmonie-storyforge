---
name: produce
description: Produce StoryForge episodes - free AI drafts, Claude polishes and runs the quality gate, draws the SVG scenes, renders with voice-over and checks the result.
---

Make 4 approved episodes for today (CLAUDE.md "Quality over quantity"): series that
`python storyforge.py status` says need an episode, best retention first, plus a new pilot only if
that is not enough (at most 7 episodes a day). Before writing, read the series' lines in today's
`research/*-insights.md` and fix what made viewers leave. For each:

1. `python storyforge.py draft SLUG` — a free AI writes the draft (`drafted_by` in the file). If
   every free AI is down, write the draft yourself.
2. Polish it as the head writer (CLAUDE.md "Writing an episode"): fix continuity with the bible
   and the previous episode, make the Thai natural to speak, sharpen the hook and the choices.
3. Quality gate (CLAUDE.md): ONE fresh reviewer subagent per episode; re-reviews go back to that same reviewer (SendMessage). Max 6 reviews per run.
4. Draw the scene SVGs for approved episodes (CLAUDE.md "Drawing the scenes"); reuse character
   groups from earlier episodes.
5. `python storyforge.py render SLUG N` — voice-over (one TTS request per clip, never a test or a
   redo), music, captions. Then the visual gate: `python storyforge.py frames SLUG N`, a fresh subagent scores readability, staging, color, character, motion (see CLAUDE.md); save `visual_quality`; it passes at average 7.0+ with no score below 7 (one fix round if not; leftover issues go to the next episode). Commit the new `series/*/voice/` clips.
