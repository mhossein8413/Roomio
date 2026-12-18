from django.urls import path

from .views import StudentRoomChatView, StudentRoomChatMessagesView


urlpatterns = [
    path(
        "room/",
        StudentRoomChatView.as_view(),
        name="student-room-chat",
    ),
    path(
        "room/messages/",
        StudentRoomChatMessagesView.as_view(),
        name="student-room-chat-messages",
    ),
]
