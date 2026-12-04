---
name: weekly
description: Weekly StoryForge strategy - free trend feed and ideas, vidIQ validation of the best ideas within budget, channel-level review.
---

1. `python storyforge.py trend-feed` — Google Trends / News RSS and Wikipedia, filtered in Python,
   10 ideas from a free AI (`research/<date>-trend-ideas.md`). Free.
2. Shortlist at most 3 ideas that fit the channel and are original (no retelling of real crimes,
   real people or existing films).
3. If the vidIQ tools are available and the weekly budget (about 30 credits) allows: validate the
   shortlist with `vidiq_trending_videos` (Thai, Shorts) and, for the best idea,
   `vidiq_comment_insights` mode `validate`. Log calls and credits in `research/<date>-*-vidiq.md`.
4. Competitors and craft (free): pick one recent hit from a popular Thai story/horror Shorts channel
   (from the vidIQ trending list) and one from a channel that teaches prompting / AI video making;
   `python storyforge.py analyze-url URL` on each. Keep only usable techniques in
   `research/<date>-craft.md` (5 lines at most).
5. Review the week: retention drops and subscribers per series (`insights`, `report`), what the
   analyses' LESSONs agree on.
6. Write `showrunner/<date>-weekly.md`: what to keep, change, start (a new series only if there is
   room under `max_active_series`), stop.
