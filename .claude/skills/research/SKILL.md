---
name: research
description: StoryForge research with the cheapest sources first - free trend feeds, free-AI comment digests and episode analyses, vidIQ only to validate shortlisted ideas.
---

Follow "Research" in CLAUDE.md. Cheapest first; read digests, not raw data.

Daily:
1. For each episode released about 48 hours ago without an `analysis`: `python storyforge.py analyze SLUG N`
   (Gemini watches it). If Gemini is down, judge from its stats instead.
2. For the newest released episodes: `python storyforge.py comment-digest SLUG N` and read the
   digest file it writes (not every comment).

Weekly (Mondays) — see `/weekly`.

Log what you learned in today's showrunner note; only patterns backed by data become
`bible.learnings`.
