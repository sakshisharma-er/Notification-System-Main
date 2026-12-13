import os
import re
import requests
from .models import Trigger, NotificationLog


def render_template(text: str, context: dict | None = None) -> str:
    if not text:
        return ""
    ctx = context or {}

    def _replace(match):
        key = match.group(1).strip()
        return str(ctx.get(key, match.group(0)))

    return re.sub(r"\{\{\s*([^}]+?)\s*\}\}", _replace, text)


def send_whatsapp(recipient_phone: str, body: str, template_name: str = "") -> tuple[str, str]:
    token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
    phone_number_id = os.getenv("PHONE_NUMBER_ID", "").strip()

    if not token or not phone_number_id:
        return (
            "simulated",
            f"WhatsApp sandbox keys not set. Simulated message to {recipient_phone or 'test-phone'}: {body}",
        )

    if not recipient_phone:
        return ("failed", "Recipient phone number is required for WhatsApp.")

    url = f"https://graph.facebook.com/v21.0/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    if template_name:
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient_phone,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "en_US"},
            },
        }
    else:
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient_phone,
            "type": "text",
            "text": {"body": body},
        }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code in (200, 201):
            return ("sent", resp.text)
        return ("failed", f"HTTP {resp.status_code}: {resp.text}")
    except requests.RequestException as exc:
        return ("failed", str(exc))


def send_email(recipient_email: str, subject: str, body: str) -> tuple[str, str]:
    postmark_token = os.getenv("POSTMARKAPP_TOKEN", "").strip()
    postmark_from = os.getenv("POSTMARK_FROM_EMAIL", "").strip()
    brevo_key = os.getenv("BREVO_API_KEY", "").strip()
    brevo_from = os.getenv("BREVO_FROM_EMAIL", "").strip()
    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    resend_from = os.getenv("RESEND_FROM_EMAIL", "").strip()

    if not recipient_email:
        return ("failed", "Recipient email is required.")

    if postmark_token and postmark_from:
        try:
            resp = requests.post(
                "https://api.postmarkapp.com/email",
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "X-Postmark-Server-Token": postmark_token,
                },
                json={
                    "From": postmark_from,
                    "To": recipient_email,
                    "Subject": subject or "Notification",
                    "TextBody": body,
                },
                timeout=10,
            )
            if resp.status_code in (200, 201):
                return ("sent", resp.text)
            return ("failed", f"Postmark HTTP {resp.status_code}: {resp.text}")
        except requests.RequestException as exc:
            return ("failed", str(exc))

    if brevo_key and brevo_from:
        try:
            resp = requests.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={
                    "accept": "application/json",
                    "content-type": "application/json",
                    "api-key": brevo_key,
                },
                json={
                    "sender": {"email": brevo_from},
                    "to": [{"email": recipient_email}],
                    "subject": subject or "Notification",
                    "textContent": body,
                },
                timeout=10,
            )
            if resp.status_code in (200, 201):
                return ("sent", resp.text)
            return ("failed", f"Brevo HTTP {resp.status_code}: {resp.text}")
        except requests.RequestException as exc:
            return ("failed", str(exc))

    if resend_key and resend_from:
        try:
            resp = requests.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {resend_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": resend_from,
                    "to": [recipient_email],
                    "subject": subject or "Notification",
                    "text": body,
                },
                timeout=10,
            )
            if resp.status_code in (200, 201):
                return ("sent", resp.text)
            return ("failed", f"Resend HTTP {resp.status_code}: {resp.text}")
        except requests.RequestException as exc:
            return ("failed", str(exc))

    return (
        "simulated",
        f"Email API keys not set. Simulated email to {recipient_email} | Subject: {subject} | Body: {body}",
    )


def send_web_push(subscription_id: str, title: str, body: str) -> tuple[str, str]:
    app_id = os.getenv("ONESIGNAL_APP_ID", "").strip()
    rest_key = os.getenv("ONESIGNAL_REST_API_KEY", "").strip()

    if not app_id or not rest_key:
        return (
            "simulated",
            f"OneSignal keys not set. Simulated Web Push to {subscription_id or 'browser'} | Title: {title} | Body: {body}",
        )

    payload = {
        "app_id": app_id,
        "headings": {"en": title or "Notification"},
        "contents": {"en": body},
        "isAnyWeb": True,
        "isIos": False,
        "isAndroid": False,
    }
    if subscription_id:
        payload["include_subscription_ids"] = [subscription_id]
    else:
        payload["included_segments"] = ["Subscribed Users"]

    try:
        resp = requests.post(
            "https://api.onesignal.com/notifications",
            headers={
                "Authorization": f"Key {rest_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return ("sent", resp.text)
        return ("failed", f"OneSignal HTTP {resp.status_code}: {resp.text}")
    except requests.RequestException as exc:
        return ("failed", str(exc))


def send_single_channel(template, recipient_info: dict, context: dict | None = None) -> NotificationLog:
    rendered_subject = render_template(template.subject, context)
    rendered_body = render_template(template.body, context)

    if template.channel == "whatsapp":
        recipient = recipient_info.get("phone", "")
        status, detail = send_whatsapp(recipient, rendered_body, template.whatsapp_template_name)
    elif template.channel == "email":
        recipient = recipient_info.get("email", "")
        status, detail = send_email(recipient, rendered_subject, rendered_body)
    elif template.channel == "web_push":
        recipient = recipient_info.get("subscription_id", "")
        status, detail = send_web_push(recipient, rendered_subject, rendered_body)
    else:
        recipient = ""
        status, detail = ("failed", f"Unknown channel: {template.channel}")

    return NotificationLog.objects.create(
        trigger_key=template.trigger.key,
        channel=template.channel,
        recipient=recipient,
        status=status,
        response_detail=detail,
    )


def fire_trigger(trigger_key: str, recipient_info: dict, context: dict | None = None) -> list[NotificationLog]:
    try:
        trigger = Trigger.objects.get(key=trigger_key)
    except Trigger.DoesNotExist:
        return []

    logs = []
    for template in trigger.templates.filter(is_enabled=True):
        if not template.body and not template.whatsapp_template_name:
            continue
        logs.append(send_single_channel(template, recipient_info, context))
    return logs
