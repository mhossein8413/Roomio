from django.urls import path

from chat.api.compat_views import (
    FrontendRoomChatInfoView,
    FrontendRoomChatMessagesView,
)

urlpatterns = [
    path(
        "",
        FrontendRoomChatInfoView.as_view(),
        name="frontend-room-chat-info",
    ),
    path(
        "messages/",
        FrontendRoomChatMessagesView.as_view(),
        name="frontend-room-chat-messages",
    ),
]