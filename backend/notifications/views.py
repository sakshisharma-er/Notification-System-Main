import os
from django.contrib.auth import authenticate
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from .models import Trigger, NotificationTemplate, NotificationLog
from .serializers import (
    TriggerSerializer,
    NotificationTemplateSerializer,
    NotificationLogSerializer,
)
from .services import fire_trigger, send_single_channel


DEFAULT_TRIGGERS = [
    ("login", "Login", "User signs in on the website"),
    ("logout", "Logout", "User signs out"),
    ("not_logged_in_1_day", "Not logged in for 1 day", "User has not visited the website for 24 hours"),
    ("not_logged_in_1_week", "Not logged in for 1 week", "User has not visited for 7 days"),
    ("password_reset", "Password reset", "User asks to reset password"),
    ("order_placed", "Order placed", "User completes a purchase"),
]


def ensure_default_triggers():
    if Trigger.objects.exists():
        return
    for key, name, desc in DEFAULT_TRIGGERS:
        trigger = Trigger.objects.create(key=key, name=name, description=desc)
        for channel in ("whatsapp", "email", "web_push"):
            NotificationTemplate.objects.create(
                trigger=trigger,
                channel=channel,
                is_enabled=True,
                subject=f"{name} Notification" if channel in ("email", "web_push") else "",
                body=f"Hello {{{{name}}}}, {name.lower()} event triggered!",
            )


class TriggerViewSet(viewsets.ModelViewSet):
    queryset = Trigger.objects.all().prefetch_related("templates")
    serializer_class = TriggerSerializer

    def list(self, request, *args, **kwargs):
        ensure_default_triggers()
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        trigger = serializer.save()
        for channel in ("whatsapp", "email", "web_push"):
            NotificationTemplate.objects.get_or_create(
                trigger=trigger,
                channel=channel,
                defaults={
                    "is_enabled": True,
                    "subject": f"{trigger.name} Notification" if channel != "whatsapp" else "",
                    "body": "",
                },
            )


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer

    @action(detail=True, methods=["post"])
    def toggle(self, request, pk=None):
        template = self.get_object()
        template.is_enabled = not template.is_enabled
        template.save()
        return Response(NotificationTemplateSerializer(template).data)

    @action(detail=True, methods=["post"], url_path="test-send")
    def test_send(self, request, pk=None):
        template = self.get_object()
        recipient_info = {
            "phone": request.data.get("phone", ""),
            "email": request.data.get("email", ""),
            "subscription_id": request.data.get("subscription_id", ""),
        }
        context = request.data.get("context", {"name": "Admin User", "email": recipient_info["email"]})
        log = send_single_channel(template, recipient_info, context)
        return Response(NotificationLogSerializer(log).data)

    @action(detail=True, methods=["post"], url_path="sync-whatsapp")
    def sync_whatsapp(self, request, pk=None):
        template = self.get_object()
        if template.channel != "whatsapp":
            return Response({"detail": "Only applicable to WhatsApp templates."}, status=400)
        template.whatsapp_status = "approved"
        template.save()
        return Response(NotificationTemplateSerializer(template).data)


class NotificationLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NotificationLog.objects.all()[:100]
    serializer_class = NotificationLogSerializer


@api_view(["POST"])
def fire_event(request):
    ensure_default_triggers()
    trigger_key = request.data.get("trigger_key")
    if not trigger_key:
        return Response({"detail": "trigger_key is required"}, status=status.HTTP_400_BAD_REQUEST)

    recipient_info = {
        "phone": request.data.get("phone", ""),
        "email": request.data.get("email", ""),
        "subscription_id": request.data.get("subscription_id", ""),
    }
    context = request.data.get("context", {})
    logs = fire_trigger(trigger_key, recipient_info, context)
    return Response(
        {
            "trigger_key": trigger_key,
            "dispatched": len(logs),
            "logs": NotificationLogSerializer(logs, many=True).data,
        }
    )


@api_view(["POST"])
def admin_login(request):
    username = request.data.get("username", "")
    password = request.data.get("password", "")
    admin_user = os.getenv("ADMIN_USERNAME", "admin")
    admin_pass = os.getenv("ADMIN_PASSWORD", "admin123")

    user = authenticate(username=username, password=password)
    if user is not None or (username == admin_user and password == admin_pass):
        return Response({"ok": True, "username": username, "role": "admin"})
    return Response({"ok": False, "detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(["GET"])
def health_check(request):
    return Response(
        {
            "status": "ok",
            "onesignal_app_id": os.getenv("ONESIGNAL_APP_ID", ""),
            "providers": {
                "whatsapp": bool(os.getenv("WHATSAPP_ACCESS_TOKEN") and os.getenv("PHONE_NUMBER_ID")),
                "email": bool(
                    (os.getenv("POSTMARKAPP_TOKEN") and os.getenv("POSTMARK_FROM_EMAIL"))
                    or (os.getenv("BREVO_API_KEY") and os.getenv("BREVO_FROM_EMAIL"))
                    or (os.getenv("RESEND_API_KEY") and os.getenv("RESEND_FROM_EMAIL"))
                ),
                "web_push": bool(os.getenv("ONESIGNAL_APP_ID") and os.getenv("ONESIGNAL_REST_API_KEY")),
            },
        }
    )
