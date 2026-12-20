"""Frontend-compatible REST contract for the student's current-room chat.

The legacy /chat/api/v1/ endpoints remain available. These endpoints expose
exactly the camelCase shape consumed by src/features/user/chat.
"""

import logging
from django.core.files.storage import default_storage
from django.db import DatabaseError
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from students.permissions import IsStudent
from chat.services import (
    MAX_MESSAGE_LENGTH,
    get_student_chat,
    get_student_chat_messages_cursor,
    send_student_chat_message,
)
from chat.api.v1.views import _broadcast_chat_message

logger = logging.getLogger(__name__)


def _absolute_media_url(request, image_path):
    if not image_path:
        return None

    image_path = str(image_path)
    if image_path.startswith(("http://", "https://")):
        return image_path

    storage_url = default_storage.url(image_path)
    if storage_url.startswith(("http://", "https://")):
        return storage_url
    return request.build_absolute_uri("/" + storage_url.lstrip("/"))


def _full_name(first_name, last_name):
    return " ".join(part for part in (first_name, last_name) if part).strip()


def _room_info_payload(request, conversation):
    room = conversation["room"]
    members = []

    for participant in conversation.get("participants", []):
        members.append(
            {
                "id": int(participant["user_id"]),
                "fullName": _full_name(
                    participant.get("first_name"),
                    participant.get("last_name"),
                ),
                "avatarUrl": _absolute_media_url(
                    request,
                    participant.get("profile_image"),
                ),
                # Presence tracking requires a shared presence store. Until
                # that is enabled, the API reports a safe, explicit default.
                "isOnline": False,
            }
        )

    return {
        "room": {
            "id": int(room["id"]),
            "roomNumber": str(room["room_number"]),
            "buildingName": room["block"]["name"],
        },
        "members": members,
    }


def _message_payload(request, message):
    sender_id = int(message["sender_user_id"])
    return {
        "id": int(message["id"]),
        "content": message["content"],
        "createdAt": message["created_at"],
        "sender": {
            "id": sender_id,
            "fullName": _full_name(
                message.get("sender_first_name"),
                message.get("sender_last_name"),
            ),
            "avatarUrl": _absolute_media_url(
                request,
                message.get("sender_profile_image"),
            ),
        },
        "isMine": sender_id == int(request.user.id),
    }


class FrontendRoomChatInfoView(APIView):
    """GET /api/me/room/chat/"""

    permission_classes = [IsStudent]

    def get(self, request):
        try:
            result = get_student_chat(user_id=request.user.id)
            payload = _room_info_payload(request, result["conversation"])
        except DatabaseError:
            logger.exception("Database error while retrieving frontend room chat info.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت گفت‌وگوی اتاق.",
                    "code": "student_room_chat_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "گفت‌وگوی اتاق با موفقیت دریافت شد.",
                "code": "student_room_chat_retrieved",
                **payload,
            },
            status=status.HTTP_200_OK,
        )


class FrontendChatMessagesQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(required=False, min_value=1, max_value=100, default=30)
    cursor = serializers.CharField(required=False, allow_blank=False, max_length=128)


class FrontendChatMessageCreateSerializer(serializers.Serializer):
    content = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=MAX_MESSAGE_LENGTH,
    )


class FrontendRoomChatMessagesView(APIView):
    """GET cursor-paginated messages and POST a message for the frontend."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = FrontendChatMessagesQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        params = serializer.validated_data

        try:
            result = get_student_chat_messages_cursor(
                user_id=request.user.id,
                limit=params["limit"],
                cursor=params.get("cursor"),
            )
            payload = [
                _message_payload(request, message)
                for message in result["messages"]
            ]
        except serializers.ValidationError:
            raise
        except DatabaseError:
            logger.exception("Database error while retrieving frontend room chat messages.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت پیام‌های گفت‌وگوی اتاق.",
                    "code": "student_room_chat_messages_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "results": payload,
                "nextCursor": result["next_cursor"],
                "totalCount": result["total_count"],
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = FrontendChatMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = send_student_chat_message(
                user_id=request.user.id,
                content=serializer.validated_data["content"],
            )
            _broadcast_chat_message(result)

            # The frontend's chatApi.sendMessage expects ChatMessage directly,
            # not a success envelope.
            payload = _message_payload(request, result["message"])
        except DatabaseError:
            logger.exception("Database error while sending frontend room chat message.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ارسال پیام.",
                    "code": "student_room_chat_message_send_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(payload, status=status.HTTP_201_CREATED)
