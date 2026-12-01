from django.contrib import admin

from .models import Character, Choice, CostLog, Episode, Interest, Scene, Series, Vote


class CharacterInline(admin.TabularInline):
    model = Character
    extra = 0


class SceneInline(admin.StackedInline):
    model = Scene
    extra = 0


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 3


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ("title", "genre", "status", "status_changed_at")
    list_filter = ("status", "genre")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [CharacterInline]


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ("__str__", "status", "published_at", "voting_closes_at", "views")
    list_filter = ("status", "series")
    inlines = [SceneInline, ChoiceInline]


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("episode", "choice", "voter_id", "source", "cast_at")
    list_filter = ("source", "episode__series")


admin.site.register(CostLog)
admin.site.register(Interest)
