import logging
from django.core.files.storage import default_storage
from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from tenants.permissions import IsOrganizationAdmin
from students.permissions import IsStudent
from dormitories.services import (
    create_block,
    get_organization_blocks,
    get_organization_block_options,
    get_organization_block_detail,
    update_organization_block,
    delete_organization_block,
    set_existing_block_gender,
    create_room,
    create_bed,
    get_room_beds,
    get_student_rooms,
    get_student_room_detail,
    get_organization_block_rooms,
    get_organization_room_detail,
    update_organization_room,
    delete_organization_room,
)
from .serializers import (
    BlockCreateSerializer,
    BlockUpdateSerializer,
    BlockGenderSetSerializer,
    RoomCreateSerializer,
    BedCreateSerializer,
    StudentRoomListQuerySerializer,
    RoomUpdateSerializer,
)
from rest_framework.exceptions import NotFound

logger = logging.getLogger(__name__)


def _absolute_media_url(request, value):
    """Convert stored media paths to absolute URLs for the student client."""
    if not value:
        return None
    value = str(value)
    if value.startswith(("http://", "https://")):
        return value
    try:
        return request.build_absolute_uri(default_storage.url(value))
    except Exception:
        logger.exception("Could not build an absolute profile-image URL.")
        return None


def _make_room_detail_media_absolute(request, result):
    """Normalize every profile/review avatar nested in the room-detail payload."""
    def normalize_review(review):
        author = review.get("author") or {}
        if "avatarUrl" in author:
            author["avatarUrl"] = _absolute_media_url(request, author.get("avatarUrl"))

    room = result.get("room") or {}
    for roommate in result.get("roommates") or room.get("roommates") or []:
        if "profileImage" in roommate:
            roommate["profileImage"] = _absolute_media_url(
                request, roommate.get("profileImage")
            )
        for review in roommate.get("reviews") or []:
            normalize_review(review)

    reviews = result.get("reviews") or room.get("reviews") or []
    for review in reviews:
        normalize_review(review)

    for bed in result.get("beds") or room.get("beds") or []:
        student = bed.get("student") or {}
        if "profileImage" in student:
            student["profileImage"] = _absolute_media_url(
                request, student.get("profileImage")
            )
        if "photo" in bed:
            bed["photo"] = _absolute_media_url(request, bed.get("photo"))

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


class OrganizationBlockOptionsView(APIView):
    """Return only block IDs, names and floor counts for one organization."""

    permission_classes = [IsStudent] 

    def get(self, request, organization_id):
        try:
            result = get_organization_block_options(
                organization_id=organization_id,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving block options.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت فهرست ساختمان‌ها.",
                    "code": "block_options_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "فهرست ساختمان‌ها با موفقیت دریافت شد.",
                "code": "organization_block_options_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationBlockDetailView(APIView):
    """Retrieve, edit and permanently delete a block for its organization admin."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id, block_id):
        try:
            block = get_organization_block_detail(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving organization block detail.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت جزئیات بلوک.",
                    "code": "organization_block_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "جزئیات بلوک با موفقیت دریافت شد.",
                "code": "organization_block_retrieved",
                "block": block,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, organization_id, block_id):
        serializer = BlockUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            block = update_organization_block(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while updating organization block.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ویرایش بلوک.",
                    "code": "organization_block_update_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "اطلاعات بلوک با موفقیت ویرایش شد.",
                "code": "organization_block_updated",
                "block": block,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, organization_id, block_id):
        try:
            result = delete_organization_block(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while permanently deleting organization block.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در حذف کامل بلوک.",
                    "code": "organization_block_deletion_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "بلوک و تمام اطلاعات وابسته آن با موفقیت حذف شدند.",
                "code": "organization_block_deleted",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationBlockGenderSetView(APIView):
    """Set gender exactly once for a legacy block without an assigned gender."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, block_id):
        serializer = BlockGenderSetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = set_existing_block_gender(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
                gender=serializer.validated_data["gender"],
            )
        except DatabaseError:
            logger.exception("Database error while assigning legacy block gender.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در تعیین جنسیت بلوک.",
                    "code": "block_gender_assignment_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": (
                    "جنسیت بلوک قبلاً با همین مقدار تعیین شده است."
                    if result["already_assigned"]
                    else "جنسیت بلوک با موفقیت تعیین شد و قابل تغییر نیست."
                ),
                "code": (
                    "block_gender_already_assigned"
                    if result["already_assigned"]
                    else "block_gender_assigned"
                ),
                "block": result,
            },
            status=status.HTTP_200_OK,
        )


class RoomCreateView(APIView):
    """
    Create a room inside a block belonging to an organization.
    Only active organization administrators can access this endpoint.
    """

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id, block_id):
        try:
            result = get_organization_block_rooms(
                organization_id=organization_id,
                block_id=block_id,
                actor_user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while listing organization block rooms.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اتاق‌های بلوک.",
                    "code": "organization_rooms_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "فهرست اتاق‌های بلوک با موفقیت دریافت شد.",
                "code": "organization_rooms_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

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


class OrganizationRoomDetailView(APIView):
    """Retrieve, edit and safely deactivate a room for its organization admin."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id, block_id, room_id):
        try:
            room = get_organization_room_detail(
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
                actor_user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving organization room detail.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت جزئیات اتاق.",
                    "code": "organization_room_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "جزئیات اتاق با موفقیت دریافت شد.",
                "code": "organization_room_retrieved",
                "room": room,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, organization_id, block_id, room_id):
        serializer = RoomUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            room = update_organization_room(
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
                actor_user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while updating organization room.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ویرایش اتاق.",
                    "code": "organization_room_update_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "اطلاعات اتاق با موفقیت ویرایش شد.",
                "code": "organization_room_updated",
                "room": room,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, organization_id, block_id, room_id):
        try:
            result = delete_organization_room(
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
                actor_user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while deleting organization room.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در حذف اتاق.",
                    "code": "organization_room_delete_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": (
                    "اتاق قبلاً غیرفعال شده است."
                    if result["alreadyDeleted"]
                    else "اتاق با موفقیت حذف شد."
                ),
                "code": (
                    "organization_room_already_deleted"
                    if result["alreadyDeleted"]
                    else "organization_room_deleted"
                ),
                **result,
            },
            status=status.HTTP_200_OK,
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

        _make_room_detail_media_absolute(request, result)

        return Response(
            {
                "success": True,
                "message": "جزئیات اتاق با موفقیت دریافت شد.",
                "code": "student_room_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )