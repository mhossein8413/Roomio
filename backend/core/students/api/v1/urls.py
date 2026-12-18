from django.urls import path

from .views import (
    StudentCreateView,
    StudentProfileView,
    OrganizationStudentBlockView,
)

urlpatterns = [
    path(
        "organizations/<int:organization_id>/students/",
        StudentCreateView.as_view(),
        name="student-create",
    ),
    path(
        "organizations/<int:organization_id>/students/<int:student_id>/block/",
        OrganizationStudentBlockView.as_view(),
        name="organization-student-block",
    ),
    path(
        "profile/",
        StudentProfileView.as_view(),
        name="student-profile",
    ),
]