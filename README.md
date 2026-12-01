# HARMONIE StoryForge

ระบบหลังบ้านสำหรับซีรีส์ YouTube Shorts ที่ผู้ชมโหวตเลือกเนื้อเรื่อง (ช่อง *The Audience Effect*)

## วงจรการทำงาน (Autopilot)

```
ทุก 30 นาที  Windsor.ai → ยอดวิว/การดูจนจบ/ไลก์ ต่อคลิป + คอมเมนต์ "A/B/C" นับเป็นโหวต
ทุก 15 นาที  ปิดโหวตที่ครบเวลา → ซีรีส์ไป PRODUCING หรือ DORMANT, ปลุกเรื่องที่มีคนขอ
06:00 ทุกวัน  Autopilot:
   1. AI Showrunner อ่านสถิติทุกเรื่อง → ไปต่อ / พัก / จบ, จด "บทเรียน" ลง Story Bible,
      สร้างซีรีส์ใหม่ถ้ายังมีที่ว่าง (ไม่เกิน MAX_ACTIVE_SERIES)
   2. AI Story Director เขียนตอนใหม่ (นำบทเรียนไปใช้) → DRAFT
   3. AI Quality Gate ตรวจบท ให้คะแนน 4 ด้าน
      - AUTONOMY=full   : ผ่านเกณฑ์ → อนุมัติเอง → render (RENDER_COMMAND) → อัปโหลด YouTube
                           ตั้งเวลาลงช่อง 12:00 / 18:00 / 21:00 ที่ว่าง
      - AUTONOMY=assist : รอคนอนุมัติใน /studio/
   ทุกขั้นตอนถูกบันทึกใน "บันทึกการทำงานของ AI" ในหน้า Studio
```

**ตัวป้องกัน:** `AUTOPILOT_ENABLED=0` หยุดทุกอย่าง · `DAILY_COST_LIMIT_THB` เพดานค่า AI ต่อวัน ·
ตอนที่ AI ตรวจแล้วไม่ผ่านจะรอคนเสมอ · Showrunner พักเรื่องระหว่างเปิดโหวตไม่ได้

## ส่วนประกอบ

| ส่วน | ไฟล์ |
|---|---|
| Models: Series, Character, Episode, Scene, Choice, Vote, Interest, CostLog | `stories/models.py` |
| AI Story Director (Claude API + structured outputs) | `stories/services/director.py`, `prompts.py` |
| Vote Decision Engine | `stories/services/voting.py` |
| Story Evolution Engine (state machine) | `stories/services/lifecycle.py` |
| อนุมัติ / เผยแพร่ | `stories/services/publishing.py` |
| YouTube upload + อ่านคอมเมนต์ (ปิดไว้เป็นค่าเริ่มต้น) | `stories/services/youtube.py` |
| Render manifest สำหรับ Remotion (1080×1920, 12 fps) | `stories/services/render.py` |
| Automation loop + Celery tasks | `stories/services/automation.py`, `stories/tasks.py`, `config/celery.py` |
| หน้าเว็บโหวต `/`, `/s/<slug>/` และ Studio `/studio/` | `stories/views.py`, `stories/templates/` |
| Windsor.ai connector (สถิติ + คอมเมนต์) | `stories/services/windsor.py` |
| AI Showrunner / AI Quality Gate | `stories/services/showrunner.py`, `quality.py` |
| Autopilot (render, อัปโหลดตามช่องเวลา, ตัวป้องกัน) | `stories/services/autopilot.py` |

## รันบนเครื่อง (ไม่ใช้ Docker)

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...    # .env ไม่ถูกโหลดอัตโนมัติเมื่อรันนอก Docker
python manage.py migrate
python manage.py seed_demo      # สร้างซีรีส์ตัวอย่าง 3 เรื่อง
python manage.py createsuperuser
python manage.py runserver      # http://localhost:8000  และ  /studio/
python -m pytest                # test ไม่เรียก API จริง ไม่เสียเงิน
```

## รันด้วย Docker (web + worker + beat + Postgres + Redis)

```bash
cp .env.example .env            # ใส่ DJANGO_SECRET_KEY และ ANTHROPIC_API_KEY
docker compose up -d --build
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py createsuperuser
```

## คำสั่งที่ใช้บ่อย

| คำสั่ง | หน้าที่ |
|---|---|
| `run_autopilot` | รัน Autopilot ทันที (เหมือนรอบ 06:00) |
| `windsor_check` | ทดสอบการเชื่อม Windsor.ai |
| `produce_episodes [--limit N]` | ให้ AI เขียนตอนสำหรับซีรีส์ที่พร้อม |
| `close_due_votes` | ปิดโหวตที่หมดเวลา + ปลุกซีรีส์ที่มีคนขอ |
| `export_manifest <episode_id>` | พิมพ์ JSON สำหรับ Remotion |
| `youtube_auth --client-secret client_secret.json` | เชื่อมช่อง YouTube (ทำครั้งเดียวบนเครื่องที่มีเบราว์เซอร์) |

## ข้อควรระวัง

- **ต้นทุน:** ตอนหนึ่งใช้ Claude ประมาณ 10k–20k tokens บันทึกไว้ใน CostLog และแสดงใน Studio
- **การนับคอมเมนต์เป็นโหวต** (`COMMENT_VOTES=windsor`): Windsor.ai ให้แค่ชื่อที่แสดงของผู้คอมเมนต์ ไม่ใช่ channel ID คนชื่อซ้ำจึงนับเป็นคนเดียว ควรตรวจ YouTube API Services Terms สำหรับการใช้งานนี้ด้วย
- **Windsor.ai API key อยู่ใน URL** (Windsor รองรับแค่วิธีนี้) โค้ดซ่อน key จาก error ทุกจุดแล้ว แต่ควรเปลี่ยน key เป็นระยะ
- **RENDER_COMMAND รันใน container `worker`** ซึ่งไม่มี Node.js ถ้า Remotion อยู่บนเครื่อง ให้รัน worker บนเครื่องโดยตรง (`celery -A config worker`) หรือทำ image ที่มี Node + Remotion
- **โหวตบนเว็บ** แยกผู้ใช้ด้วย session cookie จึงลบคุกกี้แล้วโหวตซ้ำได้ ถ้าจะใช้จริงจังควรเพิ่มการล็อกอินหรือ rate limit
- คลิปอัปโหลดพร้อมประกาศ `containsSyntheticMedia` (เนื้อหาสร้างด้วย AI) ตามข้อกำหนดของ YouTube
