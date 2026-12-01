from django.urls import path

from stories import views

urlpatterns = [
    path("", views.home, name="home"),
    path("s/<slug:slug>/", views.series_detail, name="series_detail"),
    path("s/<slug:slug>/revive/", views.request_revival, name="request_revival"),
    path("e/<int:episode_id>/vote/", views.vote, name="vote"),
    path("studio/", views.studio, name="studio"),
    path("studio/autopilot/", views.studio_run_autopilot, name="studio_run_autopilot"),
    path("studio/episode/<int:episode_id>/review/", views.studio_review, name="studio_review"),
    path("studio/close-votes/", views.studio_close_votes, name="studio_close_votes"),
    path("studio/series/<int:series_id>/generate/", views.studio_generate, name="studio_generate"),
    path("studio/episode/<int:episode_id>/", views.studio_episode, name="studio_episode"),
    path("studio/episode/<int:episode_id>/approve/", views.studio_approve, name="studio_approve"),
    path("studio/episode/<int:episode_id>/publish/", views.studio_publish, name="studio_publish"),
    path("studio/episode/<int:episode_id>/manifest.json", views.studio_manifest, name="studio_manifest"),
]
