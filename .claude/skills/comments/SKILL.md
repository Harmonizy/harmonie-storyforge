---
name: comments
description: Handle StoryForge comments - free-AI digest of what viewers say, then replies and moderation through Windsor.ai.
---

1. `python storyforge.py comment-digest SLUG N` for the newest released episodes; read the digest.
2. From its draft replies, post the good ones (rewrite if needed; short, friendly Thai, no
   spoilers): `python storyforge.py action reply_to_comment '{"comment_id": "...", "text": "..."}'`.
3. Hold or reject spam and abuse it found: `action moderate_comment` with `heldForReview` or
   `rejected`.
4. At most about 10 write actions a day; log each in today's showrunner note.
