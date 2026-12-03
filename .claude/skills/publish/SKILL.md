---
name: publish
description: Publish StoryForge videos - upload approved episodes to free Shorts slots and a due long-form compilation through Windsor.ai.
---

1. For every free Shorts slot today and tomorrow morning (`UPLOAD_SLOTS`), the oldest approved
   episode: `python storyforge.py upload SLUG N` (renders if needed). Stop on the first failure and
   report it; the episode stays `approved`.
2. If `status` marks "long-form due" for a series: `python storyforge.py upload-long SLUG` (at most
   one a day).
3. Note links and release times in today's showrunner note.
