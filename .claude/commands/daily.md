---
description: Run the StoryForge daily routine (Windsor sync, votes, showrunner, write, review, draw, render, upload)
---

Run the StoryForge daily routine, following CLAUDE.md:

1. `python storyforge.py sync` — if Windsor.ai fails, say why and continue with the data on disk.
2. `python storyforge.py close-votes`
3. Showrunner: read `python storyforge.py report`, decide per series, update `series.json`
   files, write `showrunner/<today>.md`.
4. `python storyforge.py status`. For each series that needs an episode written (at most 3 today),
   write it as a draft, run the quality gate (a fresh subagent if you can), and for approved
   episodes draw the scene art.
5. Upload: if an approved episode is waiting, follow "Uploading" in CLAUDE.md for one episode
   per free release slot. Then do the day's comment replies and moderation (the last paragraph
   of "Uploading" in CLAUDE.md) and log them in today's showrunner note.
6. `python storyforge.py validate` and `python -m pytest -q`; fix anything that fails.
7. Commit with a message listing what changed, and push to the branch you started on.
8. Report in Thai: Windsor result, decisions, episodes written with their scores, what was
   uploaded (YouTube link and release time), and anything that failed or needs the owner.
