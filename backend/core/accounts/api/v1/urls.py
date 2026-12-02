from django.urls import path

from .views import (
    LoginView,
    RefreshView,
    MeView,
    ChangePasswordView,
)

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", RefreshView.as_view(), name="refresh"),
    path("me/", MeView.as_view(), name="me"),
    path("change-password/",ChangePasswordView.as_view(),name="change-password",),
]