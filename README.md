# HARMONIE StoryForge (MVP)

ระบบหลังบ้านสำหรับซีรีส์ YouTube Shorts ที่ผู้ชมโหวตเลือกเนื้อเรื่อง

## สิ่งที่มีใน MVP นี้
| ส่วน | ไฟล์ | หน้าที่ |
|---|---|---|
| Models | `stories/models.py` | Series (+ Story Bible / Story State), Character, Episode, Choice, Vote, CostLog |
| Vote Decision Engine | `stories/services/voting.py` | แยกตัวเลือกจากคอมเมนต์, 1 คน 1 โหวต (นับโหวตล่าสุด), ปิดโหวตตามเวลา, ขั้นต่ำ 10 โหวต, ตัดสินกรณีเสมอ |
| Story Evolution Engine | `stories/services/lifecycle.py` | State machine: PILOT → VOTING → PRODUCING → ACTIVE / DORMANT → REVIVED → COMPLETED |
| Daily Scheduler | `stories/services/scheduler.py` | เลือกซีรีส์ลงช่อง Discovery 12:00 / Continuation 18:00 / Prime 21:00 |
| AI Prompt Builder | `stories/services/prompts.py` | สร้าง prompt ตอนถัดไปจาก Story Bible + ตัวละคร + ผลโหวต (ยังไม่เรียก API จริง) |
| Command | `close_due_votes` | ปิดโหวตตอนที่หมดเวลา แล้วอัปเดตสถานะซีรีส์ |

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
