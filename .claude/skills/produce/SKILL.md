---
name: produce
description: Produce StoryForge episodes - free AI drafts, Claude polishes and runs the quality gate, draws the SVG scenes, renders with voice-over and checks the result.
---

Make enough approved episodes for at least 5 releases today (CLAUDE.md "Daily minimum"): every series
that `python storyforge.py status` says needs an episode, plus new series' pilots if that is not
enough (at most 8 episodes a day). For each:

1. `python storyforge.py draft SLUG` — a free AI writes the draft (`drafted_by` in the file). If
   every free AI is down, write the draft yourself.
2. Polish it as the head writer (CLAUDE.md "Writing an episode"): fix continuity with the bible
   and the previous episode, make the Thai natural to speak, sharpen the hook and the choices.
3. Quality gate (CLAUDE.md), preferably by a fresh subagent. Approve or rewrite once.
4. Draw the scene SVGs for approved episodes (CLAUDE.md "Drawing the scenes"); reuse character
   groups from earlier episodes.
5. `python storyforge.py render SLUG N` — voice-over (one TTS request per clip, never a test or a
   redo), music, captions. Look at the contact sheet and fix bad scenes. Commit the new `series/*/voice/` clips.
