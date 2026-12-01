# HARMONIE StoryForge

ระบบหลังบ้านสำหรับซีรีส์ YouTube Shorts ที่ผู้ชมโหวตเลือกเนื้อเรื่อง (ช่อง *The Audience Effect*)

## วงจรการทำงาน

```
06:00  Celery beat → AI Story Director (Claude) เขียนตอนใหม่ → สถานะ DRAFT
       ↓  คนตรวจใน /studio/ แล้วกด "อนุมัติ"   (ไม่มีอะไรเผยแพร่เองโดยไม่ผ่านคน)
       ↓  ดาวน์โหลด Render Manifest → Remotion สร้าง MP4
       ↓  อัปโหลด YouTube (หรือกรอก video ID) → เปิดโหวต 48 ชม.
ทุก 15 นาที  ปิดโหวตที่ครบเวลา → ซีรีส์ไป PRODUCING (มีคนสนใจ) หรือ DORMANT (ไม่มี)
       ↓  DORMANT + ผู้ชมกด "อยากดูต่อ" ครบ 20 คน → REVIVED → AI เขียนต่อ
```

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
| `produce_episodes [--limit N]` | ให้ AI เขียนตอนสำหรับซีรีส์ที่พร้อม |
| `close_due_votes` | ปิดโหวตที่หมดเวลา + ปลุกซีรีส์ที่มีคนขอ |
| `export_manifest <episode_id>` | พิมพ์ JSON สำหรับ Remotion |
| `youtube_auth --client-secret client_secret.json` | เชื่อมช่อง YouTube (ทำครั้งเดียวบนเครื่องที่มีเบราว์เซอร์) |

## ข้อควรระวัง

- **ต้นทุน:** ตอนหนึ่งใช้ Claude ประมาณ 10k–20k tokens บันทึกไว้ใน CostLog และแสดงใน Studio
- **การนับคอมเมนต์เป็นโหวต** ปิดไว้ (`YOUTUBE_COMMENT_VOTING=0`) ควรตรวจ YouTube API Services Terms ก่อนเปิด ระหว่างนี้ใช้หน้าเว็บโหวตแทน
- **โหวตบนเว็บ** แยกผู้ใช้ด้วย session cookie จึงลบคุกกี้แล้วโหวตซ้ำได้ ถ้าจะใช้จริงจังควรเพิ่มการล็อกอินหรือ rate limit
- คลิปอัปโหลดพร้อมประกาศ `containsSyntheticMedia` (เนื้อหาสร้างด้วย AI) ตามข้อกำหนดของ YouTube
