---
name: daily
description: Run the whole StoryForge day (sync, votes, research, showrunner, produce, publish, comments) by chaining the other StoryForge skills. Use for the scheduled daily run.
---

Run the StoryForge day, following CLAUDE.md. Scripts and free AIs do the repetitive work; you
decide, polish and fix. After each step append one line to the "## Progress" section of
`showrunner/<today>.md` (create it if needed) so `/resume` can continue after an interruption.

1. `/health` — note which services are down; plan around them.
2. `python storyforge.py sync` then `python storyforge.py close-votes`.
3. `/research` (daily part; the weekly part only on Mondays, see `/weekly`).
4. Showrunner: read `python storyforge.py report` and today's research files, decide per series,
   update `series.json`, and open a new series only if fewer than 2 episodes can be released today
   (CLAUDE.md "Quality over quantity"). Use `research/<today>-insights.md` (retention drops, subscribers). Write the decisions in `showrunner/<today>.md`.
5. `/produce` — write, polish, review, draw and render what is needed.
6. `/publish` — upload Shorts to free slots and a long-form video if one is due.
7. `/comments` — digest, reply, moderate.
8. `python storyforge.py validate` and `python -m pytest -q`; fix failures.
9. Commit (message lists what changed) and push to the branch you started on.
10. Report in Thai, briefly (save tokens): Windsor result, research findings, decisions, episodes and their scores,
    uploads (links and release times), which free AI / TTS providers did the work, and anything
    that failed and what you did about it.
