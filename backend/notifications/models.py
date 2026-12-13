from django.db import models


class Trigger(models.Model):
    key = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.key})"


class NotificationTemplate(models.Model):
    CHANNEL_WHATSAPP = "whatsapp"
    CHANNEL_EMAIL = "email"
    CHANNEL_WEB_PUSH = "web_push"
    CHANNEL_CHOICES = [
        (CHANNEL_WHATSAPP, "WhatsApp"),
        (CHANNEL_EMAIL, "Email"),
        (CHANNEL_WEB_PUSH, "Web Push"),
    ]

    trigger = models.ForeignKey(
        Trigger, on_delete=models.CASCADE, related_name="templates"
    )
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)
    is_enabled = models.BooleanField(default=True)
    subject = models.CharField(max_length=255, blank=True, default="")
    body = models.TextField(blank=True, default="")
    whatsapp_template_name = models.CharField(max_length=120, blank=True, default="")
    whatsapp_status = models.CharField(max_length=32, default="approved")
    variable_mappings = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("trigger", "channel")
        ordering = ["trigger_id", "channel"]

    def __str__(self):
        return f"{self.trigger.key} - {self.channel}"


class NotificationLog(models.Model):
    trigger_key = models.CharField(max_length=64)
    channel = models.CharField(max_length=20)
    recipient = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=32)  # sent, failed, simulated
    response_detail = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.status}] {self.trigger_key} -> {self.channel}"
