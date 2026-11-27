from django.contrib import admin
from django.db.models import Count

from .models import Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "leader", "member_count")
    list_filter = ("project",)
    list_select_related = ("project", "leader")
    search_fields = ("name", "project__name")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_member_count=Count("members"))

    @admin.display(description="Members", ordering="_member_count")
    def member_count(self, obj):
        return obj._member_count
