---
name: analyze
description: Analyse why a StoryForge episode or any YouTube video works or not, from real stats, Gemini video analysis and comments.
---

1. Own episode: `python storyforge.py analyze SLUG N`, plus its synced `stats` and
   `comment-digest`. Competitor video: `python storyforge.py analyze-url URL`.
2. Compare the analysis with the numbers (retention, votes, likes) before believing it.
3. Write the conclusion and at most one LESSON in today's research or showrunner note; add it to
   `bible.learnings` only when the data supports it.
