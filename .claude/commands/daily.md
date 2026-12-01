---
description: Run the StoryForge daily routine (Windsor sync, votes, showrunner, write + review episodes)
---

Run the StoryForge daily routine, following CLAUDE.md:

1. `python storyforge.py sync` — if Windsor.ai fails, say why and continue with the data on disk.
2. `python storyforge.py close-votes`
3. Showrunner: read `python storyforge.py report`, decide per series, update `series.json`
   files, write `showrunner/<today>.md`.
4. `python storyforge.py status`. For each series that needs an episode written (at most 3 today),
   write it as a draft, then run the quality gate and approve or leave it for the human.
5. `python storyforge.py validate` and `python -m pytest -q`; fix anything that fails.
6. Commit with a message listing what changed, and push.
7. Report in Thai: Windsor result, decisions, episodes written and their scores, anything a human must do
   (render/upload approved episodes, then `python storyforge.py publish SLUG N VIDEO_ID`).
