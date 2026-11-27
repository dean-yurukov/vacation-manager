from django.contrib import admin

from .models import LeaveRequest


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("requester", "leave_type", "start_date", "end_date", "half_day", "approved", "created_at")
    list_filter = ("leave_type", "approved", "half_day")
    list_select_related = ("requester",)
    search_fields = ("requester__username", "requester__first_name", "requester__last_name")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "approved_at")
