import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.db import DatabaseError
from django.core.serializers.json import DjangoJSONEncoder
from rest_framework.exceptions import PermissionDenied, ValidationError

from chat.services import get_student_chat, send_student_chat_message

logger = logging.getLogger(__name__)


def _json_safe(value):
    """Convert datetime/date/Decimal and other Django JSON values to primitives."""
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


class StudentRoomChatConsumer(AsyncJsonWebsocketConsumer):
    """Real-time chat for current students who share an active room."""

    async def connect(self):
        user = self.scope.get("user")
        auth_error = self.scope.get("chat_auth_error")

        if user is None or not getattr(user, "is_authenticated", False):
            await self.close(code=4401)
            return

        # Defense in depth: no organization admin or super admin can join.
        if getattr(user, "role", None) != "STUDENT":
            await self.close(code=4403)
            return

        if auth_error:
            await self.close(code=4403 if auth_error != "invalid_token" else 4401)
            return

        self.user_id = user.id

        try:
            chat = await database_sync_to_async(get_student_chat)(user_id=self.user_id)
        except (PermissionDenied, ValidationError):
            await self.close(code=4403)
            return
        except DatabaseError:
            logger.exception("Database error while opening room chat WebSocket.")
            await self.close(code=1011)
            return

        self.conversation = chat["conversation"]
        self.conversation_id = self.conversation["id"]
        self.group_name = self._group_name(self.conversation_id)

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json(
            {
                "type": "connected",
                "conversation": _json_safe(self.conversation),
            }
        )

    async def disconnect(self, close_code):
        group_name = getattr(self, "group_name", None)
        if group_name:
            await self.channel_layer.group_discard(group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if not isinstance(content, dict):
            await self._send_error("invalid_payload", "ساختار پیام ارسالی معتبر نیست.")
            return

        event_type = content.get("type", "message")
        if event_type not in {"message", "send_message"}:
            await self._send_error("unsupported_event", "نوع رویداد پشتیبانی نمی‌شود.")
            return

        message_content = content.get("content")
        try:
            result = await database_sync_to_async(send_student_chat_message)(
                user_id=self.user_id,
                content=message_content,
            )
        except ValidationError as exc:
            await self._send_error("validation_error", str(exc.detail))
            return
        except PermissionDenied as exc:
            await self._send_error("permission_denied", str(exc.detail))
            await self.close(code=4403)
            return
        except DatabaseError:
            logger.exception("Database error while sending a chat WebSocket message.")
            await self._send_error("database_error", "خطا در ذخیره پیام.")
            return

        # Room occupancy may have changed since this socket connected. The
        # service synchronizes the conversation; move this socket to its new
        # private group before broadcasting the committed message.
        new_conversation_id = result["conversation_id"]
        if new_conversation_id != self.conversation_id:
            old_group_name = self.group_name
            await self.channel_layer.group_discard(old_group_name, self.channel_name)
            self.conversation_id = new_conversation_id
            self.group_name = self._group_name(new_conversation_id)
            await self.channel_layer.group_add(self.group_name, self.channel_name)

        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat.message",
                "message": _json_safe(result["message"]),
            },
        )

    async def chat_message(self, event):
        await self.send_json(
            {
                "type": "message",
                "message": _json_safe(event["message"]),
            }
        )

    async def _send_error(self, code, message):
        await self.send_json(
            {
                "type": "error",
                "code": code,
                "message": message,
            }
        )

    @staticmethod
    def _group_name(conversation_id):
        return f"roomchat_{int(conversation_id)}"
