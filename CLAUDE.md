# StoryForge — instructions for Claude Code

StoryForge runs a YouTube Shorts channel ("น้องขจีน้อย") of interactive, audience-voted story series
in many genres. Viewers vote for choice A, B or C in the comments; the next episode follows the
winning choice.

**Direction (owner, 2026-12-08): mature stories, no Khajee.** Khajee's series are paused (`khajee-friendly-spirits` finishes with EP3, then pause it); write no new Khajee episodes. New series are original adult horror, thriller and dark folklore with their own casts (first: `thai-ghosts`, standalone Thai ghost retellings). Violence and death are allowed as dramatized fiction; no sexual content (YouTube removes it and can strike the channel) and no graphic gore, which age-restricts a Short and kills its reach. Adult relationships (jealousy, affairs, obsession) are fine as plot, never shown sexually. `made_for_kids: false`. No person is needed to narrate or lead a clip (owner, 2026-12-10): tell it through places, objects, POV shots, or let the ghost or an object speak; show people only when the story needs them, and the visual gate then judges the main subject (ghost, object, place) as the "character". Study hits for formats and craft (`research/2026-12-04-hits-vidiq.md`),
never copy a concept, title or character.

## How the work is split (keep Claude Pro usage low)

- **Scripts** (`storyforge.py`, `trends.py`, `audio.py`, `llm.py`) do everything repetitive or
  exact: Windsor.ai, vote counting, trend feeds, validation, rendering, voice-over, uploads.
  Never count votes or edit stats by hand — run the script.
- **Free AIs** (`llm.py`: Gemini, Groq, OpenRouter free models, tried in order) draft episodes,
  digest comments and turn trend feeds into ideas.
- **Claude** decides, polishes the Thai, runs the quality gate, draws the scenes and fixes what the
  scripts cannot. Read the digests and research files the scripts write rather than raw data.
- **Save tokens everywhere (from the owner):** read only the files a step needs, prefer `head`/`grep` to
  whole files, never print long JSON or logs, keep notes and replies short, and skip a step whose input
  has not changed.

The daily routine is split into skills under `.claude/skills/` (`/daily` chains `/health`,
`/research`, `/produce`, `/publish`, `/comments`; `/weekly`, `/analyze`, `/resume` on demand).
There is no database: everything lives in JSON / Markdown files in git.

## Files

- `series/<slug>/series.json` — `title`, `genre`, `status` (`active` | `paused` | `completed`),
  `logline`, `bible` (`rules`, `tone`, `visual_style`, `learnings`), `characters`
  (`name`, `personality`, `appearance`, `alive`), `decisions` (written by `close-votes`),
  optional `voice` (narrator).
- `series/<slug>/epNN.json` — one episode. Status goes `draft` → `approved` → `published` → `closed`.

```json
{
  "number": 1,
  "title": "Thai title",
  "status": "draft",
  "continues_from": null,
  "scenes": [{"narration": "Thai", "visual_prompt": "English", "duration_seconds": 8}],
  "choices": [{"label": "A", "text": "Thai"}, {"label": "B", "text": "..."}, {"label": "C", "text": "..."}],
  "character_deaths": [],
  "quality": null
}
```

`continues_from` is `{"episode": N, "label": "B", "text": "..."}` copied from the series'
last decision; `null` for a pilot.

## Commands

```
python storyforge.py status          # what each series needs next
python storyforge.py report          # channel data for the showrunner (JSON)
python storyforge.py sync            # Windsor.ai -> stats + comment votes into episode files
python storyforge.py close-votes     # close ended voting windows, record winners
python storyforge.py validate        # must pass before every commit
python storyforge.py render SLUG N   # MP4 into media/ (needs the episode's art)
python storyforge.py upload SLUG N   # render if needed, upload to YouTube via Windsor.ai, mark published
python storyforge.py frames SLUG N   # frame sheets for the visual gate (media/review/)
python storyforge.py upload-info SLUG N    # preview the upload parameters (title, release slot, ...)
python storyforge.py upload-long SLUG     # build + upload the 16:9 long-form compilation ("compile" = build only)
python storyforge.py insights            # retention drops by scene + likes/subs per episode -> research/
python storyforge.py analyze SLUG N       # Gemini watches a released episode: what works, what not, LESSON
python storyforge.py analyze-url URL      # same for any public YouTube video (e.g. a competitor's hit)
python storyforge.py trends               # trend research with Gemini + Google Search (paid tier only)
python storyforge.py comments SLUG N      # comments with ids, newest first (for replies)
python storyforge.py comment-digest SLUG N  # free AI groups comments + drafts replies -> research/
python storyforge.py draft SLUG           # free AI drafts the next episode (then you polish it)
python storyforge.py trend-feed           # free trend feeds -> filtered in Python -> 10 ideas
python storyforge.py health               # which services work right now
python storyforge.py action NAME '<json>' # any other Windsor.ai YouTube write action
python -m pytest -q
```

## Writing an episode (head writer)

Start from `python storyforge.py draft SLUG` (a free AI's draft, marked `drafted_by`); if every
free AI is down, write it yourself. Then polish it as the head writer of an interactive
story studio:

- Read `series.json` and the previous episode in full first. Never contradict the bible, a rule,
  a dead character or an earlier event. Apply every item in `bible.learnings` — they come from
  real audience data.
- If there is a decision, the episode must follow directly from the winning choice.
  A pilot introduces the world and the main character, then hooks the viewer.
- **Any format, follow the trends (owner, 2026-12-07: "no limits, follow trends, many kinds, no episodes or
  comments needed"):** pick whatever the current research says is working on Thai and global Shorts and vary it
  from clip to clip: one-off stories, comedy skits, what-if, POV, "ขจีสงสัย" explainers with a twist, folklore
  comedy, relatable numbers, mini-musicals, satisfying loops, reaction or challenge formats, myth vs fact, and so on.
  Voted series (three choices A, B, C) and standalone clips (`"standalone": true`, no `choices`) are both fine; a
  standalone clip may end on a `"question"` for the comments or just end (no question, no episode numbering in the
  title). Narrator, first person or dialogue, any of them. Length 15-120 s, 3-14 scenes of 2-12 s. The only fixed
  craft rules: hook in the first 2-3 seconds, no slow setup or recap, and natural spoken Thai.
- If it is a voted series: follow the winning choice directly, and end on three clearly different choices.
- Narration is read by a voice; `visual_prompt` is English and describes each character with the same wording
  every time, taken from `appearance`.
- **Who speaks:** a scene that is another character's line gets `"speaker": "แม่"` (name box on the caption,
  that character's voice from the series' `"voices": {"แม่": "Kore"}`, and ขจี's mouth stays still); leave
  it out when ขจี speaks (his mouth moves; `"talk": false` keeps it still when the line is only his thoughts). At most two different voices per episode. A scene may add one
  `"sfx"`: `pop`, `whoosh`, `tick` (ticking clock), `boing` (comic), `sting` (shock), `chime` (magic/idea), `scare` (jumpscare only).
- **Content rules = YouTube's Community Guidelines** (violent or graphic content policy,
  support.google.com/youtube/answer/2802008): dramatized violence is fine when it is clearly fiction
  (animation helps); avoid graphic gore, torture or dismemberment shown in detail, and titles meant to shock,
  because they get the video age-restricted (hidden from signed-out and under-18 viewers, which kills Shorts
  reach) or removed. Never: sexual content, self-harm instructions, real people or real victims of real crimes,
  harm to children shown graphically, hate. Original work only, no copyrighted characters. Never reuse the
  previous episode's structure or lines.
- Save as `status: "draft"`, `quality: null`. Set `character_deaths` and update `alive` in
  `series.json` if someone dies.

## Drawing the scenes

Each approved episode needs one illustration per scene: `series/<slug>/art/epNN/sceneK.svg`
(K = 1..number of scenes). Draw them after the episode passes the quality gate.

- SVG with `viewBox="0 0 1080 1920"`, self-contained (no external images or fonts), no text.
- The bottom ~40% is covered by the caption, so keep faces and the key action in the top 60%.
- **Graphics are free too (owner, 2026-12-07):** any art style, set, layout or camera that suits the clip and the
  trend (flat, storybook, paper cut-out, pixel, comic panels, split screen, close-up meme faces, big text-free
  infographic shapes...). The art direction below is a default that worked, not a limit; only ขจี's identity
  lock, readability at phone size (faces and key props above the caption) and the content rules are fixed.
- **Art direction (owner, 2026-12-05: the old art floated, did not connect, was hard to read and too dark):**
  one set per episode (a room or yard with a visible floor and a horizon around y 1180), drawn once and reused,
  changing only framing between scenes unless the story moves; ขจี big (scale 1.0-1.6), feet on the floor
  with his shadow, never floating; a rich palette chosen for the story's mood and each moment (owner: too few colours, and backgrounds
  in ขจี's own green/yellow/red made everything blend): backgrounds and props use colours that contrast with
  him (sky blues, teals, lavenders, pinks, oranges, browns, night indigos with warm lights), his greens,
  yellows and reds only as small, occasional accents (owner), so he always pops; even spooky moments stay readable, never murky; one clear action per scene with the prop at his hands and
  a matching face/pose; only objects recognisable at phone size, no abstract shapes. Sample:
  `research/2026-12-05-art-direction.png`. `data-chick="0"` hides Puifai when the story needs him elsewhere.
- Follow `bible.visual_style` and draw each character from `appearance` with the same shapes and
  colours every time: copy the character's SVG group from the previous episode's art instead of
  redrawing it.
- Show the moment the narration describes; vary framing (wide, close-up, detail) between scenes.
- Make it move (free, no extra tokens): give one to three elements per scene a class `fx-drift` (fog,
  clouds), `fx-float`, `fx-sway` (lamps, hair, hanging things), `fx-flicker` (lights), `fx-pulse` (glows),
  `fx-blink` (eyes), `fx-breathe` (a body) or `fx-shake` (rare, for a shock). Each scene also gets a camera
  move, cycled automatically; set `"camera"` in the scene (`in`, `out`, `up`, `down`, `left`, `right`,
  `still`) when the moment needs a specific one, e.g. `up` to reveal something tall.
- **Realistic AI stills (owner, 2026-12-12: the hand-coded realistic pixel art "looked very bad"; chose a free local model).** Horror series draw each scene with `python tools/art/sdgen.py SLUG N` (SDXL-Turbo on the CPU, ~1 min a scene, free; setup and scene options in its docstring): the `visual_prompt` becomes a cinematic still, embedded in sceneK.svg with fog/flicker overlays, and the series renders with `"pixel": 6, "accent": "photo"` (pixelated, no fixed palette). Write visual prompts as film shots: place, object, POV, one red light. Redo one scene with `--scenes K --seed S`. The real.py notes below are the retired method.
- **Realistic pixel art (owner, 2026-12-10: "pixelart realistic").** New clips use `tools/art/real.py` on the same grid: real adult proportions (~7.5 heads tall, no chibi), ordered-dither gradients (`dgrad`), textured materials, `r_sky`, `r_moon`, `r_treeline`, `r_water` (with the moon's reflection), `r_reeds`, `r_boat`, `r_woman_ghost`, `r_rider`; the noir look and one red light stay. Sample: `research/2026-12-10-realistic-pixel-sample.png`. Add new realistic sprites/sets to real.py. **Close-ups must stay realistic (owner 2026-12-10):** never zoom a small sprite for a face shot (it turns into big blocks); draw the close-up natively large at zoom 1 with `r_portrait(l, cx, cy, kind, expr)` (kinds `woman_ghost`, `man`, `woman`; expr `calm`, `sad`, `fear`, `scream`; sample `research/2026-12-10-realistic-closeups.png`). **Jumpscares, rarely (owner 2026-12-10):** about one clip in three may have ONE jumpscare, never in scene 1 and never two clips in a row: a short 1-2 s scene with `"sfx": "scare"`, `"camera": "still"`, little or no narration, and the face from `r_scare()` on a layer with class `fx-scare nolight` (lunges in, then shakes); scary, never gory. Everything below about pixel.py still applies (grid, zoom, layers, motion classes, noir).
- **Pixel art only (owner, 2026-12-08: the old flat/chibi style is cancelled).** Draw every scene with
  `tools/art/pixel.py` on the 180x320 grid (16-bit console look, dark blues + one accent, ONE light source with a
  hard flickering shaft, side-on game view, outlined sprites). One-liners: `K(x, y, face, pose, face_b, pose_b, cls,
  puifai_on)` for ขจี, `PF(x, y, pose)` for Puifai (her own sprite now: stand, flap, cheer, peck, sleep), `walk(x, y, face, cls="fx-stroll"|"fx-stroll-l"|"", puifai_on)` for ขจี walking (4-frame cycle wf0..wf3, turns toward
  the way he walks, crosses 80 cells in 7 s; "" walks on the spot), `P(x, y, kind,
  face, pose, talk=, ghost=)` for the cast (mom, grandma, dad, kid, uncle); sets `room`, `lane`, `shop` (+`counter`),
  `market`, `hill` (each takes a bg and a light layer); props `prop(p_*, ...)` (lamp, clock, bowl, cart, vase, flower,
  coin, leaf, bun, umbrella, glass, melon, slice, sprout, balloon, heart, bubble, anger, zz, spark, notes, orb);
  close-ups with `scene(..., zoom=2|3, focus=(x, y))` (use zoom 2 for character beats, zoom 1 for establishing shots). Not limited by vector shapes (owner 2026-12-08: "make it prettier"): each layer is painted pixel by pixel and embedded as a crisp PNG, sprites get automatic light-side rims, shadow bands and soft contact shadows from the set's one light, and sets use translucent `beam`/`halo`/`pool` light, banded `vgrad` skies, `stars`, `bricks`, `planks`; `write_palettes()` rebuilds the render palette (up to 256 colours incl. the lit/shadow mixes). Feet stand at `FLOOR + 20`. **House look = noir (owner 2026-12-08, from the reference clip "ประตูบานที่ 13"):** call `noir()` at the top of the episode script; it darkens sets toward near-black indigo and keeps sprites lit with a strong rim. Light the set with ONE red source: `noir_light(Layer("fx-flicker"), x, y, "hot", spread=, slats=)` (bloom, slatted shaft, floor stripes) and `corners(Layer("nolight"))` for pitch-black upper corners; glowing things (fridge, moon) go on a `Layer("nolight")` so noir does not dim them; `silhouette(..., rim="hot")` reads against a dark wall. Examples: `tools/art/khajee-mix-ep06.py`, `khajee-strange-worlds-ep04.py`. Add any new sprite, set or prop to
  pixel.py so the next clip reuses it. Motion: `cls` takes the fx-* classes from `render/render.mjs` (their distances are screen px, whatever the zoom); two-frame sprites
  swap with alta/altb. Check still previews first and render once. The tools in `tools/art/kit.py`/`cast.py` are the
  retired style: do not use them for new clips.
- Save tokens: reuse backgrounds and character groups from earlier scenes and episodes, keep paths simple.
  Place ขจี with one line, `<use data-char="khajee" data-face="happy" data-pose="wave" transform="translate(X Y) scale(S)"/>`
  (feet at X,Y; about 880*S tall, so keep Y - 880*S above 280 (the title banner covers the top) and his
  face above y 1150); `render` swaps in the group from `characters/khajee.svg`. Faces: `default`, `happy`,
  `surprised`, `sad`, `worried`, `determined`; poses: `down`, `cheer`, `wave`, `point`, `think`, `wai`, `sit` (on the floor: put Y 130 lower). Match the
  face to the line: an expression change between scenes is what makes him feel alive. Build an episode's scenes with a small Python script of shared pieces.

**Music (owner 2026-12-10):** the score must fit the story and stay quiet under the voice: the bed plays at 0.22 and ducks hard (ratio 14) whenever someone speaks; HORROR uses `synth_horror` (low drone, swells, wind, a distant dissonant bell, no melody). Never raise the music to compete with narration.

`render` turns the art plus the Thai narration into a vertical MP4: captions, a slow zoom, an
end card listing the choices, a Thai voice-over and a quiet original score per genre that ducks
under the voice (`audio.py`). TTS providers are tried in `TTS_ORDER` (default Gemini, Azure,
Google Cloud, VachanaTTS last), each only if available: Gemini TTS (`GEMINI_TTS`; models in
`GEMINI_TTS_MODELS`, the free tier allows 10 requests a day per model), VachanaTTS (free MIT Thai
model run on the CPU, no quota; its 63 MB voice downloads from HuggingFace on first use; voice
`VACHANA_VOICE`, default `th_f_2`, or a series' `"vachana_voice"`: `th_f_1`, `th_f_2`, `th_m_1`,
`th_m_2`), Azure Speech (`AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION`), Google Cloud TTS
(`GOOGLE_TTS_API_KEY`). ElevenLabs is off by default because its free plan does not allow
commercial use; add `elevenlabs` to `TTS_ORDER` only on a commercial plan.

**Voice quota rule (from the owner): voice each clip once and use it — no tests, no redos.**
Never synthesise speech to try a voice, a model or a setting, and never regenerate a clip that
already exists. With Gemini first, `render` voices the whole episode in ONE request (one voice, or two as
a multi-speaker conversation) and cuts it into scene clips at the pauses, so the free quota (counted in
requests) covers about ten episodes a day; only a request refused for quota (which
costs nothing) moves to the next model. A Gemini clip that runs far longer than its text is not
redone with Gemini: VachanaTTS (no quota) makes it instead. The Groq Whisper check is off
(`SPEECH_CHECK=0`); turn it on only if the owner asks. Every clip is saved in git under
`series/<slug>/voice/epNN/` (commit it), so re-renders and compilations never spend TTS quota
again; a clip is redone only if its narration or voice changed. Scenes stretch to fit the
voice. When a provider runs out mid-episode the next one fills in, so an episode can mix two
voices: if that happens, say so in the report and consider re-rendering it once the first
provider has quota again (delete that episode's `voice/epNN/` folder first) — only if the owner
asks, since that spends quota again.
If no voice can be made the render fails and the episode stays `approved` for the next run;
with no key at all the video has captions and music only. A series can pick its narrator with an
optional `"voice"` in `series.json` (a Gemini prebuilt voice name such as `Kore`, the default).
Gemini gets the narration text alone: adding a style note made it improvise. Write narration to
be spoken aloud: short sentences, no symbols or abbreviations the voice would read oddly.
**Visual gate (owner, 2026-12-05: "no one checks the animation"):** after rendering, run
`python storyforge.py frames SLUG N` (frame sheets, one frame a second, plus a motion strip in
`media/review/`) and give them to a fresh subagent reviewing as a strict animation director who did not
draw it, with the episode's narration per scene. It scores 1–10 `readability` (each scene's moment
understood at phone size, key prop and face above the caption), `staging` (set and framing connect,
varied shots, characters grounded), `color` (rich, story-fitting palette, he pops, bright enough),
`character` (ขจี on-model with the identity lock, faces/poses match the lines, other characters drawn
properly, not stick figures) and `motion` (something moves in every scene, camera varies). Save it as
`"visual_quality": {"approved": true, "scores": {...}, "issues": [], "reviewed_at": "..."}`. **Rule (owner, 2026-12-07,
after 16 rounds where reviewers contradicted each other):** `frames` first runs a script check (every scene drawn,
something animated); then ONE fresh reviewer; `upload` passes it when the average of the five scores is at least 7.0
(owner 2026-12-10, was 7.5) and none is below 7 (`VISUAL_MIN_AVG`, `VISUAL_MIN_SCORE`). A failed review: fix the issues once, re-render (voice
clips are reused) and review once more. The reviewer's other issues go into the next episodes' art, not more rounds;
real viewer retention (`insights`) is the final judge of what art works.

**Art styles per series:** a series may pick its own art style in `bible.visual_style` (flat vector,
storybook watercolour look, paper cut-out, chibi, pixel, ink-and-wash folklore...). ขจี is redrawn in
that style, but his key features and colours never change: the `identity_lock` items (fluffy blond hair
with ahoge, green eyes, forest-green beret and capelet with gold trim, red bow, clover pin, brown bag and
shoes, Puifai the chick on the beret). The default `<use data-char="khajee">` group is the flat style.

**Pixel art (owner, 2026-12-08: the channel's current look, visual concept only).** A series with `"pixel": 6` renders
as 16-bit console pixel art: each frame shrinks to 180x320, snaps to a fixed 32-colour palette with no dithering
(`render/palette-<accent>.png`: dark blues and shadows plus one accent, `"accent": "red"` default or `"neon"` for robot
stories), then grows back 6x with sharp blocks; captions stay crisp. Draw it natively with `tools/art/pixel.py` (owner 2026-12-08: the old flat/chibi style is cancelled; every cell is drawn on the 180x320 grid, sprites have a dark outline, close-ups use `scene(zoom=2|3)` so pixels stay uniform); the kit's `pixroom()` is only a stopgap. Old notes:  (side-on
game room, navy brick wall, ONE light source: window or lamp, hard-edged flickering `shaft()`, parallax `dust()`, an
accent stripe) and keep ขจี lit and big. Only the look was adopted: ขจี stays the lead (no "no people" rule) and the art is
still drawn in SVG by the kit, not generated by an AI video model. Still previews look smooth; run them through the
same ffmpeg chain (`scale=180:320:flags=area`, `paletteuse=dither=none`, `format=rgb24`, `scale=1080:1920:flags=neighbor`)
to judge colours.

## Quality gate

Every draft is reviewed before it can be approved. Review as a strict script editor who did
not write it: re-read the bible and previous episode, then the draft. Reject anything that
contradicts the bible or earlier events, repeats the previous episode, contains disallowed
content, has unnatural Thai, or has choices that are not clearly different. When unsure, reject.
**One reviewer per episode (owner, 2026-12-09):** give the review to ONE fresh subagent (so the writer does not
grade itself) and send every re-review of that episode back to the SAME reviewer (SendMessage), never a new one,
so its notes stay consistent; it checks only whether its own earlier issues were fixed plus anything new the fix broke.

Write the result into the episode:

```json
"quality": {"approved": true, "scores": {"originality": 8, "consistency": 9, "hook": 8, "thai_quality": 8},
            "issues": [], "reviewed_at": "ISO 8601"}
```

Scores are 1–10. Set `status: "approved"` only when `approved` is true and every score is at
least 8 (`QUALITY_MIN_SCORE`, owner 2026-12-05; episodes released before passed at 7); `validate` enforces this. A failed draft is rewritten against
the review's issues and reviewed again, by the same reviewer; after three failed reviews, start a fresh take (new premise) with the same reviewer.
At most 6 reviews per episode in a run; if it still fails, leave it `draft` for the next run. Nobody reviews the channel by hand, so keep the gate strict.

## Showrunner

Run `python storyforge.py report`, then decide from the data. Retention
(`average_view_percentage`) and votes matter more than raw views. Be decisive but do not
pause a series on one weak episode.

For each series choose `continue`, `pause` (keeps failing to hold viewers), `complete`
(story reached a natural ending) or `no_change`, and add at most one concrete lesson to
`bible.learnings` (keep the last 10). Only change status after voting has closed.
**6 Shorts a day (owner, 2026-12-08: "upload more"; the YouTube Data API free quota allows about 6; quality gate unchanged)** (`DAILY_MIN_UPLOADS`).
`status` prints today's count and how many approved episodes
are waiting. A voted series gives about one episode every two days (24-hour vote), a standalone series one a
day, so keep up to 6 series active (`max_active_series`, 6), mixing both: pause or complete the weakest by
retention and subscribers first. Open a new series only when today's writable plus approved episodes are fewer than 6: an original premise starring
ขจี in the `series.json` format, in a genre the channel has not run lately, guided by the research files. Give every new series
`"tts_order": ["gemini"]`, a Gemini `"voice"` (ขจี speaks: `Puck`) and `"vachana_voice": "th_m_1"`.
**VachanaTTS is always the last resort (owner: its voice is poor).** Gemini's free tier counts requests and
one request voices a whole episode; if it runs out, the render fails and the episode waits
for tomorrow's quota. Only when today would otherwise have no upload at all, render with
`TTS_LAST_RESORT=1 python storyforge.py render SLUG N` (adds Vachana after the series' providers).

**Transition to ขจี (owner's decision, 2026-12-04):** release the five approved non-Khajee pilots first
(they are out). When fewer than 4 approved episodes are waiting, open the first Khajee series, and from then on
open only Khajee series; pause the old series one by one as `insights` shows them weakest, until every
active series stars him. Old series that hold viewers well may finish their story first.

Write a short Thai summary of what you decided and why in `showrunner/YYYY-MM-DD.md`.

## Research (feeds the showrunner)

Use evidence, not guesses, and fall back when a service is out of quota:

- **Where viewers leave and what wins followers (every run, free):** `insights` reads each released
  episode's retention curve from Windsor about 48 hours and again 7 days after release, maps the biggest
  drop to its scene, and writes `research/<date>-insights.md` (avg %, hold at 3 s and at the end, likes
  per 1k views, subscribers gained, shares). Read that file, not raw data. Run `analyze` on every episode
  it lists as weak, and write the next episodes against the drops (e.g. a slow scene 3 -> shorter setups).
- **Craft from prompt / AI-video channels (weekly, 1 video):** pick one recent popular video from a channel
  that teaches prompting or AI video making (Claude, Gemini, image/video prompts, AI storytelling) and run
  `analyze-url` on it; keep only techniques we can apply (visual prompts, hooks, SVG/animation, narration)
  in `research/<date>-craft.md`.
- **Why an episode worked or not:** about 48 hours after release (stats synced), run
  `analyze SLUG N` once per episode. It saves `research/<date>-<slug>-epNN-analysis.md` and a
  `LESSON:` in the episode file; weigh it with the real retention and votes before adding it to
  `bible.learnings`. If Gemini is unavailable, judge from the stats and comments yourself.
- **Trends (weekly, e.g. Mondays):** `trends`. It needs Gemini's Google Search tool (paid tier);
  when it fails, research with your own web search instead: what story formats, hooks and themes
  are rising on Thai and global YouTube Shorts / TikTok this week. Save notes in
  `research/<date>-trends.md`. Pick one or two competitor hits and run `analyze-url` on them.
- **Comments:** run `comment-digest SLUG N` for the newest episodes and read the digest (what
  viewers liked, were confused by, asked for, spam ids, draft replies) instead of every comment.
  Feed real patterns into learnings and new series ideas.
- **Free trend feed (weekly):** `trend-feed` collects Google Trends RSS (TH, US, GB, JP, KR, IN),
  Google News RSS and top Thai Wikipedia pages, filters them in Python, and asks a free AI for 10
  ideas. Use vidIQ only to validate the few ideas you would actually produce.

### vidIQ plugin (when its `mcp__vidIQ__*` tools are available)

The best source for Thai trend data, used to validate shortlisted ideas rather than to browse.
The channel is connected to vidIQ: "น้องขจีน้อย", channel id `UC2PMSmVh59qdB7_cy9ZC8Zw` (the same
channel Windsor uploads to), so `vidiq_channel_analytics_extended` with report `shorts_stayed_to_watch`
gives the real stayed-to-watch vs swiped-away of our Shorts.
The plan has **150 credits a month** (check
`vidiq_balance`, free), so spend about **30 a week** and keep 20 in reserve; log every paid call
and its result in `research/<date>-*-vidiq.md`.

| Need | Tool (credits) | Notes |
|---|---|---|
| What Thai story Shorts are hot | `vidiq_trending_videos` (5) | `videoFormat: short`, `videoTitleLanguage: th`, `titleQuery` in Thai, `sortBy: recentVphEngaged`. Weekly. |
| Rising search topics | `vidiq_keyword_research` mode `rising` (5) | `niche` in English, `language: th`. Every two weeks. |
| What the niche's viewers ask for | `vidiq_comment_insights` mode `discover` (5) | `niche` in English, `language: th`. Monthly. |
| Why a hit works | `vidiq_watch_shortform_content` | one Short from the trending list, when a format looks worth copying. |
| Breakout long-form | `vidiq_outliers` (5) | long-form only: Thai Shorts are not indexed. |
| Free | `vidiq_voiceover_list_voices`, `vidiq_trend_categories`, `vidiq_balance` | |

Avoid `vidiq_video_watch` (25 per long video) unless a compilation needs a deep comparison.
vidIQ also has Thai ElevenLabs voices (`vidiq_voiceover_generate`; Songkran = male narrator,
Nikita = female broadcaster): a last-resort voice when every TTS provider in `audio.py` fails.
Without the plugin, use Gemini (`analyze`, `trends`) and your own web search as above.
The 2026-12-03 scan (`research/2026-12-03-trends-vidiq.md`) found Thai folklore and belief
stories far ahead of other story Shorts; read it before planning a new series.

## Long-form videos

Besides Shorts, each series gets a 16:9 "full story" compilation: title card, then every released
episode (centred on a blurred background) with a card showing what the audience chose, chapters
in the description. `status` says when one is due (at least 3 released episodes, new ones since
the last compilation, and 7+ days since it, or right away when the series completes); then run
`upload-long SLUG`. It is released at `LONG_UPLOAD_SLOTS` (default 20:00 Bangkok) and recorded
under `compilations` in `series.json`.

## Windsor.ai plugin

`storyforge.py` calls the Windsor.ai Connectors API directly with `WINDSOR_API_KEY`, for reads and
for `upload_video`, so the daily run does not need the plugin. The Windsor.ai MCP plugin
(`mcp__Windsor_ai__*`) may also be connected. Use it for ad-hoc questions about the channel; vote counting and the stats stored in episode files still go through
`storyforge.py sync` so they stay reproducible. The connected YouTube account id is `144419`.
The current Windsor plan returns only the last 30 days (`WINDSOR_HISTORY_DAYS`).

## Uploading (authorised to run without a human)

The channel owner asked for a fully automatic daily upload. For one approved episode per free
release slot (oldest approved first):

1. MP4s live in `media/`, which is not in git: a fresh session has none, and `upload` re-renders from the committed art and
   voice clips (no TTS quota). `python storyforge.py render SLUG N` (once, after checking still previews), then the visual gate (`frames`, one fresh reviewer, average 7.0+, none below 7).
2. `python storyforge.py upload SLUG N` — **with `YT_CLIENT_ID`, `YT_CLIENT_SECRET` and `YT_REFRESH_TOKEN` set it uploads
   straight to the YouTube Data API (`youtube_api.py`, owner 2026-12-07: free quota of about 6 uploads a day;
   Windsor's plan allows 1)**, scheduled with `publishAt`, `selfDeclaredMadeForKids: false`. Without them it
   falls back to Windsor: it stages the MP4 on the `videos` branch, calls Windsor.ai's
   `upload_video` through the Connectors REST API with `WINDSOR_API_KEY` (no MCP plugin needed),
   uploads as private with `publish_at` so YouTube releases it at the slot, and marks the
   episode published with the returned video id. `upload-info SLUG N` previews the parameters.

If any step fails, stop uploading for the day, leave the episode `approved`, and report why.
The owner also authorises the other YouTube write actions without confirmation, run with
`python storyforge.py action NAME '<json params>'`: reply to a few comments on the newest
episode (short, friendly Thai, never revealing the next episode), hold or reject spam and
abuse, and fix StoryForge videos' titles or descriptions. At most about 10 such actions a
day, only on StoryForge episodes, each logged in that day's `showrunner/YYYY-MM-DD.md`.

## Guardrails

- 6 new Shorts a day (`DAILY_MIN_UPLOADS`), at most 7 episodes written per day.
  Release slots (`UPLOAD_SLOTS`, Bangkok): 16:00, 17:00, 18:00, 19:00, 20:00 and 21:30 (all after the 15:07 daily run). Long-form goes through Windsor, so it does not use the YouTube API quota. The daily run is at 15:07 because
  Windsor's shared YouTube upload capacity resets at midnight Pacific (15:00 Bangkok) and is used up by
  morning. When today's slots are used up and today has fewer than 2, `upload` releases immediately.
  At most one long-form video per day (21:00). Votes last
  `VOTING_WINDOW_HOURS` (24); each episode stores its own `voting_closes_at` (the time its
  description promised). Up to `MAX_ACTIVE_SERIES` (6) series at once.
- Never mark an episode `published` without the video id that `upload_video` returned.
- Only approved episodes (quality gate passed) are ever uploaded; always `made_for_kids: false`.
- Never print or commit `WINDSOR_API_KEY`; Windsor URLs contain it.
- `python storyforge.py validate` and `python -m pytest -q` must pass before committing.
