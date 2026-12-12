---
name: health
description: Check which StoryForge services work right now (Windsor, Gemini, Groq, OpenRouter, trend feeds, TTS order, vidIQ credits).
---

1. `python storyforge.py health`.
2. If the vidIQ tools are available, `vidiq_balance` (free) for remaining credits.
3. Summarise in one short table what is up, what is down, and what the day must avoid because of
   it (e.g. no Gemini: drafts come from Groq; no TTS at all: do not render or upload today).
