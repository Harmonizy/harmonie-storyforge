---
description: Run the StoryForge daily routine (sync, votes, research, showrunner, write, review, draw, render, upload Shorts + long-form, comments)
---

Run the StoryForge daily routine, following CLAUDE.md:

1. `python storyforge.py sync` — if Windsor.ai fails, say why and continue with the data on disk.
2. `python storyforge.py close-votes`
3. Research ("Research" in CLAUDE.md): `analyze` each episode released about 48 hours ago that
   has no `analysis` yet; read `comments` on the newest episodes; on Mondays run `trends`
   (or your own web search when it is unavailable) and `analyze-url` one or two competitor hits.
4. Showrunner: read `python storyforge.py report` plus today's research, decide per series,
   update `series.json` files (learnings, status, a new series if there is room), write
   `showrunner/<today>.md`.
5. `python storyforge.py status`. For each series that needs an episode written (at most 3 today),
   write it as a draft, run the quality gate (a fresh subagent if you can), and for approved
   episodes draw the scene art.
6. Shorts: for every free release slot today and tomorrow morning, upload the oldest approved
   episode ("Uploading" in CLAUDE.md). Commit the new `series/*/voice/` clips.
7. Long-form: for each series `status` marks "long-form due", run `upload-long SLUG` (at most
   one per day).
8. Comments: replies and moderation (the last paragraph of "Uploading" in CLAUDE.md), logged in
   today's showrunner note.
9. `python storyforge.py validate` and `python -m pytest -q`; fix anything that fails.
10. Commit with a message listing what changed, and push to the branch you started on.
11. Report in Thai: Windsor result, research findings, decisions, episodes written with their
    scores, what was uploaded (links and release times), and anything that failed and what you
    did about it (including any service that ran out of quota and which fallback was used).
