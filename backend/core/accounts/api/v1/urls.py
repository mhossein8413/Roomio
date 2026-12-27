from django.urls import path

from .views import (
    LoginView,
    RefreshView,
    MeView,
    ChangePasswordView,
    NotificationListView,
    NotificationUnreadCountView,
    NotificationReadView,
    NotificationReadAllView,
)

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", RefreshView.as_view(), name="refresh"),
    path("me/", MeView.as_view(), name="me"),
    path("change-password/",ChangePasswordView.as_view(),name="change-password",),
    path("notifications/", NotificationListView.as_view(), name="notifications-list"),
    path("notifications/unread-count/", NotificationUnreadCountView.as_view(), name="notifications-unread-count"),
    path("notifications/read-all/", NotificationReadAllView.as_view(), name="notifications-read-all"),
    path("notifications/<int:notification_id>/read/", NotificationReadView.as_view(), name="notification-read"),
]