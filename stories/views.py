from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from stories.models import AgentRun, CostLog, Episode, Interest, Series, Vote
from stories.services import automation, autopilot, director, publishing, quality, scheduler, voting, windsor
from stories.services.render import build_manifest

PUBLIC_EPISODE_STATUSES = [Episode.Status.PUBLISHED, Episode.Status.VOTING_CLOSED]


def _public_episodes(qs):
    """Published episodes that are already live (scheduled uploads stay hidden until their slot)."""
    return qs.filter(status__in=PUBLIC_EPISODE_STATUSES, published_at__lte=timezone.now())


def _voter_id(request) -> str:
    if not request.session.session_key:
        request.session.save()
    return f"web:{request.session.session_key}"


# --- public site -------------------------------------------------------------

def home(request):
    series = (
        Series.objects.filter(episodes__in=_public_episodes(Episode.objects.all()))
        .distinct().order_by("-status_changed_at")
    )
    return render(request, "stories/home.html", {"series_list": series})


def series_detail(request, slug):
    series = get_object_or_404(Series, slug=slug)
    episodes = _public_episodes(series.episodes.all()).order_by("-number")
    current = episodes.filter(status=Episode.Status.PUBLISHED).first()
    my_vote = None
    results = None
    if current:
        my_vote = current.votes.filter(voter_id=_voter_id(request)).select_related("choice").first()
        if my_vote:
            d = voting.tally(current, min_votes=0)
            results = [
                {"choice": c, "count": d.counts[c.label],
                 "pct": round(100 * d.counts[c.label] / d.total) if d.total else 0}
                for c in current.choices.all()
            ]
    asked_revival = series.interests.filter(voter_id=_voter_id(request)).exists()
    return render(request, "stories/series_detail.html", {
        "series": series, "episodes": episodes, "current": current,
        "my_vote": my_vote, "results": results, "asked_revival": asked_revival,
    })


@require_POST
def vote(request, episode_id):
    ep = get_object_or_404(_public_episodes(Episode.objects.all()), pk=episode_id, status=Episode.Status.PUBLISHED)
    label = request.POST.get("choice", "")
    if voting.record_vote(ep, _voter_id(request), label, Vote.Source.WEBSITE):
        messages.success(request, "บันทึกโหวตแล้ว เปลี่ยนใจได้จนกว่าจะปิดโหวต")
    else:
        messages.error(request, "โหวตไม่สำเร็จ (ปิดโหวตแล้ว หรือไม่ได้เลือกตัวเลือก)")
    return redirect("series_detail", slug=ep.series.slug)


@require_POST
def request_revival(request, slug):
    series = get_object_or_404(Series, slug=slug, status=Series.Status.DORMANT)
    Interest.objects.get_or_create(series=series, voter_id=_voter_id(request))
    messages.success(request, "ขอบคุณ! ถ้ามีคนอยากดูต่อมากพอ เรื่องนี้จะกลับมา")
    return redirect("series_detail", slug=slug)


# --- studio (staff only) -----------------------------------------------------

@staff_member_required
def studio(request):
    series = Series.objects.annotate(
        n_episodes=Count("episodes", distinct=True), n_votes=Count("episodes__votes", distinct=True)
    ).order_by("status", "title")
    month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return render(request, "stories/studio.html", {
        "series_list": series,
        "drafts": Episode.objects.filter(status=Episode.Status.DRAFT).select_related("series"),
        "approved": Episode.objects.filter(status=Episode.Status.APPROVED).select_related("series"),
        "voting": Episode.objects.filter(status=Episode.Status.PUBLISHED).select_related("series")
                  .annotate(n_votes=Count("votes")),
        "plan": scheduler.plan_day(),
        "cost_month": CostLog.objects.filter(created_at__gte=month_start).aggregate(t=Sum("amount_thb"))["t"] or 0,
        "cost_today": autopilot.cost_today(),
        "runs": AgentRun.objects.all()[:8],
        "autopilot": {
            "enabled": settings.AUTOPILOT_ENABLED, "autonomy": settings.AUTONOMY,
            "windsor": windsor.is_configured(), "comment_votes": settings.COMMENT_VOTES,
            "render": bool(settings.RENDER_COMMAND), "limit": settings.DAILY_COST_LIMIT_THB,
        },
    })


@staff_member_required
def studio_episode(request, episode_id):
    ep = get_object_or_404(Episode.objects.select_related("series"), pk=episode_id)
    return render(request, "stories/studio_episode.html", {
        "ep": ep,
        "decision": voting.tally(ep, min_votes=0) if ep.votes.exists() else None,
        "cost": ep.costs.aggregate(t=Sum("amount_thb"))["t"] or 0,
        "snapshot": ep.snapshots.first(),
    })


@staff_member_required
def studio_manifest(request, episode_id):
    ep = get_object_or_404(Episode, pk=episode_id)
    resp = JsonResponse(build_manifest(ep), json_dumps_params={"ensure_ascii": False, "indent": 2})
    resp["Content-Disposition"] = f'attachment; filename="{ep.series.slug}-ep{ep.number:02d}.json"'
    return resp


@staff_member_required
@require_POST
def studio_approve(request, episode_id):
    ep = get_object_or_404(Episode, pk=episode_id)
    try:
        publishing.approve(ep)
        messages.success(request, f"อนุมัติ {ep} แล้ว")
    except publishing.PublishError as e:
        messages.error(request, str(e))
    return redirect("studio_episode", episode_id=ep.pk)


@staff_member_required
@require_POST
def studio_publish(request, episode_id):
    ep = get_object_or_404(Episode, pk=episode_id)
    try:
        publishing.mark_published(ep, youtube_video_id=request.POST.get("youtube_video_id", "").strip())
        messages.success(request, f"เผยแพร่ {ep} แล้ว เปิดโหวตจนถึง {timezone.localtime(ep.voting_closes_at):%d/%m %H:%M}")
    except publishing.PublishError as e:
        messages.error(request, str(e))
    return redirect("studio_episode", episode_id=ep.pk)


@staff_member_required
@require_POST
def studio_generate(request, series_id):
    series = get_object_or_404(Series, pk=series_id)
    try:
        ep = director.generate_next_episode(series)
        messages.success(request, f"AI เขียน {ep} เสร็จแล้ว กรุณาตรวจก่อนอนุมัติ")
        return redirect("studio_episode", episode_id=ep.pk)
    except Exception as e:  # show any API/config error to the operator instead of a 500
        messages.error(request, f"สร้างตอนไม่สำเร็จ: {e}")
        return redirect("studio")


@staff_member_required
@require_POST
def studio_close_votes(request):
    lines = automation.close_due_votes() + automation.revive_requested()
    messages.info(request, " | ".join(lines) if lines else "ไม่มีโหวตที่ครบกำหนด")
    return redirect("studio")


@staff_member_required
@require_POST
def studio_review(request, episode_id):
    ep = get_object_or_404(Episode, pk=episode_id)
    try:
        r = quality.review(ep)
        messages.info(request, "ผ่านเกณฑ์" if quality.passes(r) else "ยังไม่ผ่านเกณฑ์ ดูรายละเอียดด้านล่าง")
    except Exception as e:
        messages.error(request, f"ตรวจไม่สำเร็จ: {e}")
    return redirect("studio_episode", episode_id=ep.pk)


@staff_member_required
@require_POST
def studio_run_autopilot(request):
    run = autopilot.run()
    messages.info(request, "Autopilot ทำงานเสร็จแล้ว ดูบันทึกด้านล่าง" if run.ok else "Autopilot ทำงานเสร็จ แต่มีบางขั้นตอนล้มเหลว")
    return redirect("studio")
