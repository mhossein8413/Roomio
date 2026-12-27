from django.urls import path
from .views import (
    BlockCreateView,
    OrganizationBlockOptionsView,
    OrganizationBlockDetailView,
    OrganizationBlockGenderSetView,
    RoomCreateView,
    OrganizationRoomDetailView,
    BedCreateView,
    StudentRoomListView,
    StudentRoomDetailView,
)


urlpatterns = [
    path(
        "organizations/<int:organization_id>/blocks/",
        BlockCreateView.as_view(),
        name="block-create",
    ),
    path(
        "organizations/<int:organization_id>/blocks/options/",
        OrganizationBlockOptionsView.as_view(),
        name="organization-block-options",
    ),
    path(
        "organizations/<int:organization_id>/blocks/<int:block_id>/",
        OrganizationBlockDetailView.as_view(),
        name="organization-block-detail",
    ),
    path(
        "organizations/<int:organization_id>/blocks/<int:block_id>/gender/",
        OrganizationBlockGenderSetView.as_view(),
        name="organization-block-gender-set",
    ),
    path("organizations/<int:organization_id>/blocks/<int:block_id>/rooms/",RoomCreateView.as_view(),name="room-create",),
    path(
        "organizations/<int:organization_id>/blocks/<int:block_id>/rooms/<int:room_id>/",
        OrganizationRoomDetailView.as_view(),
        name="organization-room-detail",
    ),
    path(
        "organizations/<int:organization_id>/blocks/<int:block_id>/rooms/<int:room_id>/beds/",
        BedCreateView.as_view(),name="bed-create",),
    path(
    "rooms/",
    StudentRoomListView.as_view(),
    name="student-room-list",),
    path(
        "rooms/<int:room_id>/",
        StudentRoomDetailView.as_view(),
        name="student-room-detail",),
]