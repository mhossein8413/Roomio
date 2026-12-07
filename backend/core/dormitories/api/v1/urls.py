from django.urls import path

from .views import BlockCreateView , RoomCreateView , BedCreateView


urlpatterns = [
    path(
        "organizations/<int:organization_id>/blocks/",BlockCreateView.as_view(),name="block-create",),
        path("organizations/<int:organization_id>/blocks/<int:block_id>/rooms/",RoomCreateView.as_view(),name="room-create",),
        path(
        "organizations/<int:organization_id>/blocks/<int:block_id>/rooms/<int:room_id>/beds/",
        BedCreateView.as_view(),name="bed-create",),
]