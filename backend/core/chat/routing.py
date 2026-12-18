from django.urls import path

from chat.consumers import StudentRoomChatConsumer

websocket_urlpatterns = [
    path(
        "ws/me/room/chat/",
        StudentRoomChatConsumer.as_asgi(),
        name="student-room-chat-websocket",
    ),
]
