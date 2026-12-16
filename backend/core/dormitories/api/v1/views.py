import logging
from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from tenants.permissions import IsOrganizationAdmin
from dormitories.services import create_block , get_organization_blocks , create_room , create_bed, get_room_beds
from .serializers import BlockCreateSerializer, RoomCreateSerializer, BedCreateSerializer, StudentRoomListQuerySerializer
from rest_framework.exceptions import NotFound
from students.permissions import IsStudent
from dormitories.services import (
    get_student_rooms,
    get_student_room_detail,
    create_block,
    get_organization_blocks,
    create_room,
    create_bed,get_room_beds
)

logger = logging.getLogger(__name__)

class BlockCreateView(APIView):
    """
    Create a block inside an organization.
    Only active organization administrators can access this endpoint.
    """

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id):

        # 1. Validate input data.
        serializer = BlockCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # 2. Create block.
        try:
            block = create_block(
                organization_id=organization_id,
                actor_user_id=request.user.id,
                data=serializer.validated_data,
            )

        except DatabaseError:
            logger.exception(
                "Database error while creating dormitory block."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ایجاد بلوک خوابگاه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return created block.
        return Response(
            {
                "success": True,
                "message": "بلوک با موفقیت ایجاد شد.",
                "code": "block_created",
                "block": block,
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request, organization_id):
        try:
            result = get_organization_blocks(
                organization_id=organization_id
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization blocks."
            )
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت لیست بلوک‌ها.",
                    "code": "blocks_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "لیست بلوک‌ها با موفقیت دریافت شد.",
                "code": "blocks_retrieved",
                "count": result["count"],
                "blocks": result["blocks"],
            },
            status=status.HTTP_200_OK,
        )


class RoomCreateView(APIView):
    """
    Create a room inside a block belonging to an organization.
    Only active organization administrators can access this endpoint.
    """

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, block_id):

        # 1. Validate request data.
        serializer = RoomCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # 2. Create room.
        try:
            room = create_room(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
                data=serializer.validated_data,
            )

        except DatabaseError:
            logger.exception(
                "Database error while creating dormitory room."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ایجاد اتاق.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return created room.
        return Response(
            {
                "success": True,
                "message": "اتاق با موفقیت ایجاد شد.",
                "code": "room_created",
                "room": room,
            },
            status=status.HTTP_201_CREATED,
        )

class BedCreateView(APIView):
    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, block_id, room_id):
        serializer = BedCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            bed = create_bed(
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
                actor_user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating bed")
            return Response(
                {"detail": "خطا در ذخیره‌سازی تخت."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "message": "تخت با موفقیت ایجاد شد.",
                "data": bed,
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request, organization_id, block_id, room_id):
        try:
            result = get_room_beds(
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
            )

            return Response(result, status=status.HTTP_200_OK)

        except NotFound as exc:
            return Response(
                {"detail": str(exc.detail)},
                status=status.HTTP_404_NOT_FOUND,
            )

        except DatabaseError:
            logger.exception("Database error while retrieving room beds")
            return Response(
                {"detail": "خطایی در دریافت لیست تخت‌ها رخ داد."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class StudentRoomListView(APIView):
    """
    List and filter rooms for the authenticated student.
    """

    permission_classes = [IsStudent]

    def get(self, request):

        serializer = StudentRoomListQuerySerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)

        filters = serializer.validated_data

        try:
            result = get_student_rooms(
                user_id=request.user.id,
                filters=filters,
                page=filters["page"],
                page_size=filters["page_size"],
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving student rooms."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت فهرست اتاق‌ها.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "فهرست اتاق‌ها با موفقیت دریافت شد.",
                "code": "student_rooms_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class StudentRoomDetailView(APIView):
    """
    Retrieve details of one room for the authenticated student.
    """

    permission_classes = [IsStudent]

    def get(self, request, room_id):

        try:
            result = get_student_room_detail(
                user_id=request.user.id,
                room_id=room_id,
            )

        except NotFound as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc.detail),
                    "code": "room_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving student room detail."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت جزئیات اتاق.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "جزئیات اتاق با موفقیت دریافت شد.",
                "code": "student_room_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )
