from django.urls import path

from .views import (
    StudentRelocationRequestListCreateView,
    StudentRelocationRequestRespondView,
    StudentRelocationRequestCancelView,
    OrganizationRelocationRequestListView,
    OrganizationRelocationRequestReviewView,
    StudentRoomReviewCreateView,
    StudentReviewCreateView,
    OrganizationReviewListView,
    OrganizationReviewModerationView,
    StudentPublishedRoomReviewsView,
    StudentMyPublishedReviewsView,
    StudentPublishedReviewsByStudentView,
)

urlpatterns = [
    path(
        "reviews/rooms/<int:room_id>/",
        StudentPublishedRoomReviewsView.as_view(),
        name="student-published-room-reviews",
    ),
    path(
        "reviews/students/me/",
        StudentMyPublishedReviewsView.as_view(),
        name="student-my-published-reviews",
    ),
    path(
        "reviews/students/<int:student_id>/",
        StudentPublishedReviewsByStudentView.as_view(),
        name="student-published-reviews-by-student",
    ),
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
    path(
        "relocation-requests/<int:relocation_request_id>/cancel/",
        StudentRelocationRequestCancelView.as_view(),
        name="student-relocation-request-cancel",
    ),
    path(
        "room-reviews/",
        StudentRoomReviewCreateView.as_view(),
        name="student-room-review-create",
    ),
    path(
        "student-reviews/",
        StudentReviewCreateView.as_view(),
        name="student-review-create",
    ),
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


urlpatterns += [
    path(
        "organizations/<int:organization_id>/reviews/",
        OrganizationReviewListView.as_view(),
        name="organization-review-list",
    ),
    path(
        "organizations/<int:organization_id>/reviews/<str:review_type>/<int:review_id>/moderation/",
        OrganizationReviewModerationView.as_view(),
        name="organization-review-moderation",
    ),
]
