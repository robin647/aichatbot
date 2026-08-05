from django.contrib import admin
from .models import ChatSession, ChatMessage


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "referenced_products", "latency_ms", "was_error", "created_at")
    can_delete = False
    ordering = ("created_at",)


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "session_key", "message_count", "created_at", "updated_at")
    readonly_fields = ("id", "session_key", "created_at", "updated_at")
    inlines = [ChatMessageInline]
    search_fields = ("session_key",)

    def message_count(self, obj):
        return obj.message_set.count()
    message_count.short_description = "Messages"


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "short_content", "was_error", "latency_ms", "created_at")
    list_filter = ("role", "was_error", "created_at")
    search_fields = ("content", "session__session_key")
    readonly_fields = ("session", "role", "content", "referenced_products", "latency_ms",
                        "was_error", "error_detail", "created_at")

    def short_content(self, obj):
        return (obj.content[:75] + "…") if len(obj.content) > 75 else obj.content
    short_content.short_description = "Content"

    def has_add_permission(self, request):
        return False
