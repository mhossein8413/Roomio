import json
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import DatabaseError
from django.core.serializers.json import DjangoJSONEncoder
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from students.permissions import IsStudent
from chat.services import (
    get_student_chat,
    get_student_chat_messages,
    send_student_chat_message,
)
from .serializers import (
    StudentChatMessagesQuerySerializer,
    StudentChatMessageCreateSerializer,
)

logger = logging.getLogger(__name__)


def _json_safe(value):
    """Convert Django date/time values into JSON primitives for channel layers."""
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


def _broadcast_chat_message(result):
    """Publish REST-created messages to any connected WebSocket clients."""
    try:
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        conversation_id = int(result["conversation_id"])
        async_to_sync(channel_layer.group_send)(
            f"roomchat_{conversation_id}",
            {
                "type": "chat.message",
                "message": _json_safe(result["message"]),
            },
        )
    except Exception:
        # The message is already committed. A channel-layer outage must not
        # turn a successful database write into a misleading HTTP failure.
        logger.exception("Could not broadcast REST-created chat message.")


class StudentRoomChatView(APIView):
    """Retrieve or initialize the authenticated student's current room chat."""

    permission_classes = [IsStudent]

    def get(self, request):
        try:
            result = get_student_chat(user_id=request.user.id)
        except DatabaseError:
            logger.exception("Database error while retrieving the student's room chat.")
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
                **result,
            },
            status=status.HTTP_200_OK,
        )


class StudentRoomChatMessagesView(APIView):
    """List messages or send a new message in the current room conversation."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = StudentChatMessagesQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_student_chat_messages(
                user_id=request.user.id,
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while retrieving room chat messages.")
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
                "message": "پیام‌های گفت‌وگو با موفقیت دریافت شدند.",
                "code": "student_room_chat_messages_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = StudentChatMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = send_student_chat_message(
                user_id=request.user.id,
                content=serializer.validated_data["content"],
            )
        except DatabaseError:
            logger.exception("Database error while sending a room chat message.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ارسال پیام.",
                    "code": "student_room_chat_message_send_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        _broadcast_chat_message(result)

        return Response(
            {
                "success": True,
                "message": "پیام با موفقیت ارسال شد.",
                "code": "student_room_chat_message_sent",
                **result,
            },
            status=status.HTTP_201_CREATED,
        )
