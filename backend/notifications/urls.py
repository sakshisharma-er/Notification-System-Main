from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TriggerViewSet,
    NotificationTemplateViewSet,
    NotificationLogViewSet,
    fire_event,
    admin_login,
    health_check,
)

router = DefaultRouter()
router.register(r"triggers", TriggerViewSet, basename="trigger")
router.register(r"templates", NotificationTemplateViewSet, basename="template")
router.register(r"logs", NotificationLogViewSet, basename="log")

urlpatterns = [
    path("", include(router.urls)),
    path("fire/", fire_event, name="fire-event"),
    path("admin-login/", admin_login, name="admin-login"),
    path("health/", health_check, name="health-check"),
]
