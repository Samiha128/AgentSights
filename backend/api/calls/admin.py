from django.contrib import admin

from .models import Call


@admin.register(Call)
class CallAdmin(admin.ModelAdmin):
    list_display = ("id", "agent", "original_filename", "status", "created_at")
    list_filter = ("status",)
    readonly_fields = ("content_hash", "file_size", "created_at", "updated_at")
