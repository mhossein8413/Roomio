from django.urls import path

from .views import (
    StudentCreateView,
    StudentDashboardView,
    StudentProfileView,
    OrganizationStudentDetailView,
    OrganizationStudentBlockView,
    OrganizationStudentUnblockView,
)

urlpatterns = [
    path("dashboard/", StudentDashboardView.as_view(), name="student-dashboard"),
    path(
        "organizations/<int:organization_id>/students/",
        StudentCreateView.as_view(),
        name="organization-students",
    ),
    path(
        "organizations/<int:organization_id>/students/<int:student_id>/",
        OrganizationStudentDetailView.as_view(),
        name="organization-student-detail",
    ),
    path(
        "organizations/<int:organization_id>/students/<int:student_id>/block/",
        OrganizationStudentBlockView.as_view(),
        name="organization-student-block",
    ),
    path(
        "organizations/<int:organization_id>/students/<int:student_id>/unblock/",
        OrganizationStudentUnblockView.as_view(),
        name="organization-student-unblock",
    ),
    path(
        "profile/",
        StudentProfileView.as_view(),
        name="student-profile",
    ),
]
