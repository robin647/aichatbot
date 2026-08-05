"""
Chat session and message log models.

A ChatSession maps 1:1 to a browser session (tracked via Django's session
framework, no login required) so anonymous shoppers can chat naturally and
still get contextual follow-up support. Every turn is logged for the admin
panel ("Chat Logs") and for debugging/analytics.
"""
import uuid
from django.db import models


class ChatSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_key = models.CharField(max_length=64, db_index=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Session {str(self.id)[:8]} ({self.message_set.count()} messages)"


class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"
        SYSTEM = "system", "System"

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="message_set")
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()

    # Product slugs recommended/referenced in this message, so the frontend
    # can render rich product cards without re-parsing the AI's free text.
    referenced_products = models.JSONField(default=list, blank=True)

    # Basic observability
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    was_error = models.BooleanField(default=False)
    error_detail = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        preview = (self.content[:60] + "…") if len(self.content) > 60 else self.content
        return f"[{self.role}] {preview}"
