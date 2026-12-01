from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from stories.models import Character, Choice, Episode, Scene, Series
from stories.services import publishing

DEMO = [
    {
        "title": "THE 13TH DOOR", "slug": "the-13th-door", "genre": "HORROR",
        "logline": "คุณตื่นขึ้นมาในอพาร์ตเมนต์ที่มีประตูเพิ่มขึ้นหนึ่งบานทุกเที่ยงคืน คืนนี้ประตูบานที่ 13 มีเสียงของคุณดังออกมา",
        "bible": {"rules": ["ประตูใหม่ปรากฏตอนเที่ยงคืนเท่านั้น", "ไม่มีใครนอกห้องมองเห็นประตู"],
                  "tone": "psychological horror, slow dread, no gore",
                  "visual_style": "muted teal and red, grainy 2D animation, 12 fps"},
        "characters": [("ต้น", "นักเขียนนอนไม่หลับ ช่างสังเกต แต่ไม่เชื่อตัวเอง",
                        "Thai man, late 20s, messy black hair, grey hoodie, dark circles under eyes")],
        "ep": ("ประตูบานที่ 13", ["เปิดประตู", "ทำลายประตู", "พูดตอบกลับ"]),
    },
    {
        "title": "PROJECT EDEN", "slug": "project-eden", "genre": "SCIFI",
        "logline": "นักบินอวกาศคนสุดท้ายค้นพบดาวเคราะห์ที่มีสิ่งมีชีวิตสามารถเลียนแบบความทรงจำของมนุษย์",
        "bible": {"rules": ["สิ่งมีชีวิตเลียนแบบได้เฉพาะความทรงจำที่ถูกนึกถึง"], "tone": "lonely sci-fi mystery"},
        "characters": [("ดร.มายา", "นักบินอวกาศ มีเหตุผล แต่คิดถึงลูกสาว",
                        "Thai woman, 40s, short hair, worn white spacesuit with orange stripe")],
        "ep": None,  # pilot not written yet: the AI writes it
    },
    {
        "title": "THE WORST NPC", "slug": "the-worst-npc", "genre": "COMEDY",
        "logline": "ก็อบลินเจ้าของร้านขายยาค้นพบว่าตัวเองเป็น NPC ในเกม และพยายามโกงระบบเพื่อรวย",
        "bible": {"rules": ["NPC พูดได้แค่ประโยคที่ตั้งไว้ เว้นแต่ไม่มีผู้เล่นอยู่"], "tone": "absurd comedy"},
        "characters": [("กรุ๊ก", "โลภ ฉลาดแกมโกง ใจดีลึก ๆ", "small green goblin, round glasses, potion apron")],
        "ep": None,
    },
]


class Command(BaseCommand):
    help = "Create demo series (safe to run twice: existing slugs are skipped)."

    @transaction.atomic
    def handle(self, *args, **options):
        for d in DEMO:
            if Series.objects.filter(slug=d["slug"]).exists():
                self.stdout.write(f"skip {d['slug']}")
                continue
            s = Series.objects.create(title=d["title"], slug=d["slug"], genre=d["genre"],
                                      logline=d["logline"], story_bible=d["bible"])
            for name, personality, appearance in d["characters"]:
                Character.objects.create(series=s, name=name, personality=personality, appearance=appearance)
            if d["ep"]:
                title, choices = d["ep"]
                ep = Episode.objects.create(series=s, number=1, title=title, script="(demo)")
                Scene.objects.create(episode=ep, order=1, narration="เที่ยงคืนตรง ผนังห้องผมมีประตูบานใหม่อีกแล้ว",
                                     visual_prompt="dark apartment hallway, 13 identical doors, one ajar")
                for label, text in zip("ABC", choices):
                    Choice.objects.create(episode=ep, label=label, text=text)
                publishing.approve(ep)
                publishing.mark_published(ep, published_at=timezone.now())
            self.stdout.write(self.style.SUCCESS(f"created {s}"))
