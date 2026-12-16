from django.urls import path

from .views import StudentCreateView,StudentCreateView, StudentProfileView

urlpatterns = [
    path(
        "organizations/<int:organization_id>/students/",StudentCreateView.as_view(),name="student-create",),
        path("profile/",StudentProfileView.as_view(),name="student-profile",),
]