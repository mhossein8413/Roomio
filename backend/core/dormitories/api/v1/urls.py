from django.urls import path
from .views import (
    BlockCreateView,
    RoomCreateView,
    BedCreateView,
    StudentRoomListView,
    StudentRoomDetailView,
)


urlpatterns = [
    path(
        "organizations/<int:organization_id>/blocks/",BlockCreateView.as_view(),name="block-create",),
    path("organizations/<int:organization_id>/blocks/<int:block_id>/rooms/",RoomCreateView.as_view(),name="room-create",),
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