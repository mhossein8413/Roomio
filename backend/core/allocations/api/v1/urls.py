from django.urls import path

from .views import (
    StudentBedReservationCreateView,
    OrganizationBedReservationListView,
    OrganizationBedReservationReviewView,
)


urlpatterns = [
    path(
        "reservations/",
        StudentBedReservationCreateView.as_view(),
        name="student-bed-reservation-create",
    ),
    path(
        "organizations/<int:organization_id>/reservations/",
        OrganizationBedReservationListView.as_view(),
        name="organization-bed-reservation-list",
    ),
    path(
        "organizations/<int:organization_id>/reservations/<int:reservation_id>/review/",
        OrganizationBedReservationReviewView.as_view(),
        name="organization-bed-reservation-review",
    ),
]
