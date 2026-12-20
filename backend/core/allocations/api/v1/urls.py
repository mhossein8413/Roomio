from django.urls import path

from .views import (
    StudentBedReservationCreateView,
    StudentBedReservationCancelView,
    OrganizationBedReservationListView,
    OrganizationBedReservationDetailView,
    OrganizationBedReservationReviewView,
    OrganizationBedReservationCancelView,
)
from .current_room_views import StudentCurrentRoomView

urlpatterns = [
    path("reservations/", StudentBedReservationCreateView.as_view(), name="student-bed-reservation-list-create"),
    path("reservations/<int:reservation_id>/cancel/", StudentBedReservationCancelView.as_view(), name="student-bed-reservation-cancel"),
    path("organizations/<int:organization_id>/reservations/", OrganizationBedReservationListView.as_view(), name="organization-bed-reservation-list"),
    path("organizations/<int:organization_id>/reservations/<int:reservation_id>/", OrganizationBedReservationDetailView.as_view(), name="organization-bed-reservation-detail"),
    path("organizations/<int:organization_id>/reservations/<int:reservation_id>/review/", OrganizationBedReservationReviewView.as_view(), name="organization-bed-reservation-review"),
    path("organizations/<int:organization_id>/reservations/<int:reservation_id>/cancel/", OrganizationBedReservationCancelView.as_view(), name="organization-bed-reservation-cancel"),
    path("current-room/", StudentCurrentRoomView.as_view(), name="student-current-room"),
]
