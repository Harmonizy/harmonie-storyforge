# HARMONIE StoryForge (MVP)

ระบบหลังบ้านสำหรับซีรีส์ YouTube Shorts ที่ผู้ชมโหวตเลือกเนื้อเรื่อง

## สิ่งที่มีใน MVP นี้
| ส่วน | ไฟล์ | หน้าที่ |
|---|---|---|
| Models | `stories/models.py` | Series (+ Story Bible / Story State), Character, Episode, Choice, Vote, CostLog |
| Vote Decision Engine | `stories/services/voting.py` | แยกตัวเลือกจากคอมเมนต์, 1 คน 1 โหวต (นับโหวตล่าสุด), ปิดโหวตตามเวลา, ขั้นต่ำ 10 โหวต, ตัดสินกรณีเสมอ |
| Story Evolution Engine | `stories/services/lifecycle.py` | State machine: PILOT → VOTING → PRODUCING → ACTIVE / DORMANT → REVIVED → COMPLETED |
| Daily Scheduler | `stories/services/scheduler.py` | เลือกซีรีส์ลงช่อง Discovery 12:00 / Continuation 18:00 / Prime 21:00 |
| AI Prompt Builder | `stories/services/prompts.py` | สร้าง prompt ตอนถัดไปจาก Story Bible + ตัวละคร + ผลโหวต + สไตล์ภาพ (ยังไม่เรียก API จริง) |
| Visual Style | `stories/services/visual_style.py` | สไตล์ภาพ pixel art 16-bit (9:16), กฎ "ไม่มีคนในภาพ", สร้าง prompt + negative prompt สำหรับ image model, ตรวจฉากที่มีคน |
| Command | `close_due_votes` | ปิดโหวตตอนที่หมดเวลา แล้วอัปเดตสถานะซีรีส์ |

## แนวภาพ: Pixel art, ไม่มีคน
- ทุกคลิปเป็น **pixel art 16-bit** แบบเกมยุคเก่า มุมด้านข้าง โทนน้ำเงินมืดตัดสีแดง แสงจากจุดเดียว แคนวาส 180x320 ขยาย 6 เท่าแบบ nearest-neighbour เป็น 1080x1920
- **คลิปต้นแบบที่อนุมัติแล้ว:** "ประตูบานที่ 13 EP.1" https://www.youtube.com/watch?v=NPIxPaf8DoQ ใช้ prompt ใน `REFERENCE_CLIP` และสร้างด้วย `VIDEO_SETTINGS` (MiniMax H3, 768p, 9:16) ส่วน prompt ของแต่ละฉากสร้างด้วย `build_scene_video_request()`
- กฎทั้งหมดสรุปไว้ใน `CLAUDE.md` ด้วย เพื่อให้ Claude ทำตามทุกครั้ง
- **ไม่มีคนออกมาในภาพหรือดำเนินเรื่อง** ตัวละครที่ขยับ ตัดสินใจ และเดินเรื่องเป็น สัตว์ / สิ่งมีชีวิต / หุ่นยนต์ / สิ่งของมีชีวิต / วิญญาณ (`Character.kind` ไม่มีตัวเลือก "คน")
- **กล่าวถึงคนได้** เช่น narration พูดถึงเจ้าของบ้านที่หายไป หรือตัวละครคุยกันเรื่องคน แต่คนจะไม่ปรากฏในเฟรม ให้เห็นแค่ร่องรอย (ห้องว่าง ของที่ทิ้งไว้ เสียง)
- ตัวเลือกให้โหวต (A/B/C) เป็นการกระทำของตัวละครที่ไม่ใช่คน
- ซีรีส์ปรับสไตล์ได้ผ่าน `story_bible["visual_style"]` เช่น `{"palette": "4-colour green"}` แต่ปิดกฎ "ไม่มีคน" ไม่ได้
- คำบรรยาย (narration) เป็นภาษาไทย ส่วนคำอธิบายภาพ (visual) เป็นภาษาอังกฤษ เพื่อให้ image model เข้าใจดีที่สุด และใช้ตรวจหาคำที่หมายถึงคน

## ยังไม่มี (ขั้นต่อไป)
- เรียก Claude API เขียนบทจริง, TTS, ภาพ, Remotion render
- YouTube Data API (upload, ดึงคอมเมนต์) และ Celery/Redis
- ตรวจสอบเงื่อนไข YouTube API ToS เรื่องการนับคอมเมนต์เป็นโหวต

## เริ่มใช้งาน
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver   # เปิด http://localhost:8000/admin
python -m pytest
```
