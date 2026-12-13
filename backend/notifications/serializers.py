from rest_framework import serializers
from .models import Trigger, NotificationTemplate, NotificationLog


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = [
            "id",
            "trigger",
            "channel",
            "is_enabled",
            "subject",
            "body",
            "whatsapp_template_name",
            "whatsapp_status",
            "variable_mappings",
            "updated_at",
        ]


class TriggerSerializer(serializers.ModelSerializer):
    templates = NotificationTemplateSerializer(many=True, read_only=True)

    class Meta:
        model = Trigger
        fields = ["id", "key", "name", "description", "created_at", "templates"]


class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = [
            "id",
            "trigger_key",
            "channel",
            "recipient",
            "status",
            "response_detail",
            "created_at",
        ]
