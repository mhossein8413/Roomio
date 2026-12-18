import logging

from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound, PermissionDenied

from students.permissions import IsStudent
from allocations.current_room_services import get_student_current_room

logger = logging.getLogger(__name__)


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

        return Response(
            {
                "success": True,
                "message": "اطلاعات اتاق فعلی با موفقیت دریافت شد.",
                "code": "current_room_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )
