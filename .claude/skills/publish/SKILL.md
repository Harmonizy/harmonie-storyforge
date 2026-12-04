---
name: publish
description: Publish StoryForge videos - upload approved episodes to free Shorts slots and a due long-form compilation through Windsor.ai.
---

1. Upload approved episodes oldest first with `python storyforge.py upload SLUG N` until today has
   at least 5 (`status` shows the count). Each takes the next free slot (07:00, 12:00, 17:00,
   19:00, 21:00); once today's slots are gone and today is still short, it releases at once. Stop on the first failure and
   report it; the episode stays `approved`.
2. If `status` marks "long-form due" for a series: `python storyforge.py upload-long SLUG` (at most
   one a day).
3. Note links and release times in today's showrunner note.
