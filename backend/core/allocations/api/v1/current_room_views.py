import logging
from django.core.files.storage import default_storage
from django.db import DatabaseError
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from students.permissions import IsStudent
from allocations.current_room_services import get_student_current_room

logger = logging.getLogger(__name__)


_MEDIA_KEYS = {
    "profile_image",
    "profileImage",
    "photo",
    "avatarUrl",
    "avatar_url",
    "authorPhoto",
    "author_avatar",
}


def _absolute_media_urls(value, *, request, parent_key=None):
    """Convert storage paths used for profile/review images to absolute URLs."""
    if isinstance(value, dict):
        return {
            key: _absolute_media_urls(item, request=request, parent_key=key)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [
            _absolute_media_urls(item, request=request, parent_key=parent_key)
            for item in value
        ]
    if parent_key not in _MEDIA_KEYS or not isinstance(value, str) or not value.strip():
        return value

    image_value = value.strip()
    if image_value.startswith(("http://", "https://", "data:")):
        return image_value
    try:
        if image_value.startswith("/"):
            media_url = image_value
        else:
            media_url = default_storage.url(image_value)
        return request.build_absolute_uri(media_url)
    except Exception:
        logger.exception("Could not build an absolute current-room media URL.")
        return None


class StudentCurrentRoomView(APIView):
    """Return the authenticated student's current room and roommates."""

    permission_classes = [IsStudent]

    def get(self, request):
        try:
            result = get_student_current_room(user_id=request.user.id)
        except NotFound as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc.detail),
                    "code": "current_room_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except PermissionDenied as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc.detail),
                    "code": "student_account_not_verified",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving the student's current room.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات اتاق فعلی.",
                    "code": "current_room_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        result = _absolute_media_urls(result, request=request)
        return Response(
            {
                "success": True,
                "message": "اطلاعات اتاق فعلی با موفقیت دریافت شد.",
                "code": "current_room_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )
