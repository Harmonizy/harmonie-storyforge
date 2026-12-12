# HARMONIE StoryForge

ซีรีส์ YouTube Shorts ที่ผู้ชมโหวตเลือกเนื้อเรื่องในคอมเมนต์ (ช่อง *The Audience Effect*)

เวอร์ชันนี้เล็กที่สุดเท่าที่ทำได้: **ไม่มี Django, database, Docker, Celery หรือ Redis**
มีแค่ 2 ส่วนหลัก

| ส่วน | ทำอะไร |
|---|---|
| **Claude Code** | ตัดสินใจ, เกลาบท, ตรวจคุณภาพ (Quality Gate), วาดภาพ, เป็น Showrunner — ตามกฎใน `CLAUDE.md` |
| **AI ฟรี** (Gemini, Groq, OpenRouter `:free`) | ร่างตอน, สรุปคอมเมนต์, คัดเทรนด์เป็นไอเดีย — สลับตัวสำรองอัตโนมัติ (`llm.py`) |
| **เสียงพากย์ฟรี** | Gemini TTS → VachanaTTS (โมเดลไทย MIT รันบน CPU) — พากย์ครั้งเดียวแล้วใช้เลย ไม่มีการทดสอบหรือสร้างซ้ำ |
| **Windsor.ai** | ยอดวิว / การดูจนจบ / ไลก์ ต่อคลิป + คอมเมนต์ "A/B/C" ที่นับเป็นโหวต |

`storyforge.py` ไฟล์เดียว (Python standard library ล้วน ไม่ต้อง pip install) ทำงานที่ต้องแม่นยำ:
คุยกับ Windsor.ai, นับโหวต, ตรวจรูปแบบไฟล์ตอน, สร้าง render manifest
ข้อมูลทั้งหมดเก็บเป็นไฟล์ JSON ใน git — git คือ database

## วงจรรายวัน (`/daily` ใน Claude Code)

```
1. storyforge.py sync         Windsor.ai → สถิติ + โหวตจากคอมเมนต์ ลงไฟล์ตอน
2. storyforge.py close-votes  ปิดโหวตที่ครบ 24 ชม. → บันทึกตัวเลือกที่ชนะ
3. Showrunner (Claude Code)   อ่าน report → ไปต่อ / พัก / จบ, จดบทเรียนลง bible,
                              ดู insights (คนออกช่วงไหน / คลิปไหนได้ผู้ติดตาม), ซีรีส์พร้อมกันราว 4 เรื่อง → showrunner/YYYY-MM-DD.md
4. เขียนตอนใหม่ (Claude Code) ตามตัวเลือกที่ผู้ชมโหวต → draft
5. Quality Gate               ให้คะแนน 4 ด้าน ทุกด้าน ≥ 7 → approved
6. validate + pytest → commit + push
```

7. วาดภาพแต่ละฉาก (SVG) → `storyforge.py render` ทำ MP4 → `storyforge.py upload` อัปโหลดผ่าน
   Windsor.ai (REST API ด้วย `WINDSOR_API_KEY`) วันละ 4 คลิป ตั้งเวลาเผยแพร่ 17:00, 18:30, 20:00 และ 21:30 น. เวลาไทย แล้วเริ่มนับโหวต
   ภาพ SVG ขยับได้ (class `fx-*`) + มุมกล้องต่อฉาก + film grain

รันเองทุกวัน 15:07 น. (หลังโควตาอัปโหลดของ Windsor รีเซ็ต 15:00 น.) (เวลาไทย) ด้วย scheduled task ของ Claude Code (cloud) ที่สั่ง `/daily`

## ไฟล์

```
CLAUDE.md                     กฎการเขียน, Quality Gate, Showrunner, ตัวป้องกัน
.claude/skills/             ขั้นตอนรายวัน (/daily, /produce, /publish, ...)
storyforge.py                 Windsor.ai, โหวต, validate, manifest, publish
series/<slug>/series.json     premise, story bible, ตัวละคร, ผลโหวตที่ผ่านมา
series/<slug>/epNN.json       หนึ่งไฟล์ต่อหนึ่งตอน (draft → approved → published → closed)
showrunner/YYYY-MM-DD.md      บันทึกการตัดสินใจของ Showrunner
tests/                        python -m pytest -q
```

## ตั้งค่า

ต้องการ Python 3.10+, ffmpeg, Node + Playwright (มีในเครื่อง cloud อยู่แล้ว), `pip install -r requirements.txt`
และตัวแปรใน environment (ดู `.env.example`): `WINDSOR_API_KEY` และ `GEMINI_TTS` (Gemini API key จาก Google AI Studio) สำหรับเสียงพากย์
(ไม่มีก็ได้ คลิปจะมีแค่ซับ + BGM)
และต้องเลือกช่อง YouTube ใน Windsor.ai ก่อน: https://onboard.windsor.ai?datasource=youtube

```bash
python storyforge.py windsor-check
```

```bash
python storyforge.py status
```

## ค่าใช้จ่าย

งานเขียน/ตรวจ/Showrunner ทำโดย Claude Code จึงใช้โควตาของแพ็กเกจ Claude ที่มีอยู่
ไม่มีบิล Claude API แยกต่อตอน และไม่ต้องตั้ง `ANTHROPIC_API_KEY`
