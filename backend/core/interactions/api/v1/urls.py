from django.urls import path

from .views import (
    StudentRelocationRequestListCreateView,
    StudentRelocationRequestRespondView,
    OrganizationRelocationRequestListView,
    OrganizationRelocationRequestReviewView,
)

urlpatterns = [
    path(
        "relocation-requests/",
        StudentRelocationRequestListCreateView.as_view(),
        name="student-relocation-request-list-create",
    ),
    path(
        "relocation-requests/<int:relocation_request_id>/respond/",
        StudentRelocationRequestRespondView.as_view(),
        name="student-relocation-request-respond",
    ),
]

urlpatterns += [
    path(
        "organizations/<int:organization_id>/relocation-requests/",
        OrganizationRelocationRequestListView.as_view(),
        name="organization-relocation-request-list",
    ),
    path(
        "organizations/<int:organization_id>/relocation-requests/<int:relocation_request_id>/review/",
        OrganizationRelocationRequestReviewView.as_view(),
        name="organization-relocation-request-review",
    ),
]
