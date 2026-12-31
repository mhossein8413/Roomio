import logging

from django.db import DatabaseError
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from students.permissions import IsStudent
from tenants.permissions import IsOrganizationAdmin
from interactions.ai_matching import (
    AIProviderError,
    generate_ai_recommendations,
    get_saved_ai_recommendations,
)
from interactions.services import (
    create_relocation_request,
    get_student_relocation_requests,
    respond_to_relocation_request,
    cancel_student_relocation_request,
    get_organization_relocation_requests,
    review_relocation_request,
    create_room_review,
    create_student_review,
    get_organization_reviews,
    update_review_moderation,
    get_published_room_reviews,
    get_published_student_reviews,
)
from .serializers import (
    RelocationRequestCreateSerializer,
    RelocationRequestListQuerySerializer,
    RelocationRequestRespondSerializer,
    OrganizationRelocationRequestListQuerySerializer,
    OrganizationRelocationRequestReviewSerializer,
    RoomReviewCreateSerializer,
    StudentReviewCreateSerializer,
    OrganizationReviewListQuerySerializer,
    OrganizationReviewModerationSerializer,
    PublishedReviewsQuerySerializer,
    AIRecommendationsRequestSerializer,
)

logger = logging.getLogger(__name__)

def _iso_value(value):
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _timestamp_millis(value):
    if value is None:
        return None
    return int(value.timestamp() * 1000)


def _review_status_contract(value):
    return (value or "pending").lower()


def _review_type_contract(value):
    return "room" if (value or "").upper() == "ROOM" else "person"


def _admin_review_contract(item):
    """Project database review rows into the admin frontend Review union."""
    result = {
        "id": int(item["id"]),
        "type": _review_type_contract(item.get("review_type")),
        "studentName": " ".join(
            part for part in (
                item.get("student_first_name"),
                item.get("student_last_name"),
            ) if part
        ),
        "studentNumber": item.get("student_number") or "",
        "rating": int(item["rating"]),
        "comment": item.get("comment") or "",
        "createdAt": _iso_value(item.get("created_at")),
        "status": _review_status_contract(item.get("status")),
        "roomNumber": str(item.get("room_number") or ""),
        "buildingName": item.get("building_name") or "",
    }
    if item.get("target_student_user_id") is not None:
        result["targetStudentName"] = " ".join(
            part for part in (
                item.get("target_student_first_name"),
                item.get("target_student_last_name"),
            ) if part
        )
        result["targetStudentNumber"] = item.get("target_student_number") or ""
    if item.get("moderation_note"):
        result["moderationNote"] = item["moderation_note"]
    return result


def _room_review_created_contract(item):
    room = item.get("room") or {}
    return {
        "id": int(item["id"]),
        "rating": int(item["rating"]),
        "comment": item.get("comment") or "",
        "status": _review_status_contract(item.get("status")),
        "createdAt": _iso_value(item.get("created_at")),
        "reservationId": item.get("reservation_id"),
        "room": {
            "id": room.get("room_id"),
            "roomNumber": room.get("room_number"),
            "floor": room.get("floor_number"),
            "bedId": room.get("bed_id"),
            "bedNumber": room.get("bed_number"),
            "blockId": room.get("block_id"),
            "buildingName": room.get("building"),
            "organizationId": room.get("organization_id"),
        },
    }


def _student_review_created_contract(item):
    room = item.get("room") or {}
    reviewer = item.get("reviewer") or {}
    reviewed = item.get("reviewed_student") or {}
    relation = (item.get("relationship_type") or "ROOMMATE").upper()
    relation_contract = {
        "ROOMMATE": "roommate",
        "FORMER_ROOMMATE": "former-roommate",
        "FLOOR_MATE": "floor-mate",
    }.get(relation, "roommate")
    return {
        "id": int(item["id"]),
        "rating": int(item["rating"]),
        "comment": item.get("comment") or "",
        "status": _review_status_contract(item.get("status")),
        "createdAt": _iso_value(item.get("created_at")),
        "relationshipType": relation_contract,
        "reviewer": {
            "id": reviewer.get("user_id"),
            "fullName": " ".join(
                part for part in (reviewer.get("first_name"), reviewer.get("last_name")) if part
            ),
        },
        "targetStudent": {
            "id": reviewed.get("user_id"),
            "fullName": " ".join(
                part for part in (reviewed.get("first_name"), reviewed.get("last_name")) if part
            ),
        },
        "context": {
            "type": relation_contract,
            "roomNumber": room.get("room_number"),
            "targetRoomNumber": room.get("target_room_number"),
            "floor": room.get("floor_number"),
            "buildingName": room.get("building"),
        },
    }


def _student_received_reviews_contract(result):
    summary = result.get("summary") or {}
    reviews = []
    for item in result.get("reviews", []):
        author = item.get("author") or {}
        room = item.get("room") or {}
        relation = (item.get("relationship_type") or "ROOMMATE").upper()
        relation_contract = {
            "ROOMMATE": "roommate",
            "FORMER_ROOMMATE": "former-roommate",
            "FLOOR_MATE": "floor-mate",
        }.get(relation, "roommate")
        if relation_contract == "floor-mate":
            title = "هم‌طبقه‌ای"
            description = f"طبقه {room.get('floor_number')} · {room.get('building_name') or ''}".strip(" ·")
        elif relation_contract == "former-roommate":
            title = "هم‌اتاقی سابق"
            description = f"اتاق {room.get('room_number')} · {room.get('building_name') or ''}".strip(" ·")
        else:
            title = "هم‌اتاقی"
            description = f"اتاق {room.get('room_number')} · {room.get('building_name') or ''}".strip(" ·")
        reviews.append({
            "id": int(item["id"]),
            "rating": int(item["rating"]),
            "comment": item.get("comment") or "",
            "createdAt": _iso_value(item.get("created_at")),
            "author": {
                "id": int(author.get("user_id") or 0),
                "fullName": " ".join(
                    part for part in (author.get("first_name"), author.get("last_name")) if part
                ),
                "avatarUrl": None,
            },
            "context": {
                "type": relation_contract,
                "title": title,
                "description": description,
            },
        })
    student = result.get("student") or {}
    distribution = summary.get("rating_distribution") or {}
    return {
        "student": {
            "id": student.get("user_id"),
            "firstName": student.get("first_name"),
            "lastName": student.get("last_name"),
            "studentNumber": student.get("student_number"),
        },
        "stats": {
            "averageRating": float(summary.get("average_rating") or 0),
            "totalReviews": int(summary.get("total_reviews") or 0),
            "ratingDistribution": {
                "1": int(distribution.get(1, distribution.get("1", 0)) or 0),
                "2": int(distribution.get(2, distribution.get("2", 0)) or 0),
                "3": int(distribution.get(3, distribution.get("3", 0)) or 0),
                "4": int(distribution.get(4, distribution.get("4", 0)) or 0),
                "5": int(distribution.get(5, distribution.get("5", 0)) or 0),
            },
        },
        "count": result.get("count", 0),
        "page": result.get("page", 1),
        "pageSize": result.get("page_size", 20),
        "totalPages": result.get("total_pages", 0),
        "nextPage": result.get("next_page"),
        "previousPage": result.get("previous_page"),
        "reviews": reviews,
    }


def _published_room_reviews_contract(result):
    room = result.get("room") or {}
    summary = result.get("summary") or {}
    distribution = summary.get("rating_distribution") or {}
    reviews = []
    for item in result.get("reviews", []):
        author = item.get("author") or {}
        full_name = " ".join(
            part for part in (author.get("first_name"), author.get("last_name")) if part
        )
        reviews.append({
            "id": str(item["id"]),
            "name": full_name,
            "role": "ساکن اتاق",
            "avatar": None,
            "text": item.get("comment") or "",
            "date": _iso_value(item.get("created_at")),
            "rating": float(item.get("rating") or 0),
        })
    return {
        "room": {
            "id": room.get("id"),
            "roomNumber": room.get("room_number"),
            "floor": room.get("floor_number"),
            "blockId": room.get("block_id"),
            "buildingName": room.get("building_name"),
        },
        "stats": {
            "totalReviews": int(summary.get("total_reviews") or 0),
            "averageRating": float(summary.get("average_rating") or 0),
            "ratingDistribution": {
                "1": int(distribution.get(1, distribution.get("1", 0)) or 0),
                "2": int(distribution.get(2, distribution.get("2", 0)) or 0),
                "3": int(distribution.get(3, distribution.get("3", 0)) or 0),
                "4": int(distribution.get(4, distribution.get("4", 0)) or 0),
                "5": int(distribution.get(5, distribution.get("5", 0)) or 0),
            },
        },
        "count": result.get("count", 0),
        "page": result.get("page", 1),
        "pageSize": result.get("page_size", 20),
        "totalPages": result.get("total_pages", 0),
        "nextPage": result.get("next_page"),
        "previousPage": result.get("previous_page"),
        "reviews": reviews,
    }


def _admin_reviews_contract(result):
    return {
        "stats": result.get("stats") or {
            "total": result.get("count", 0),
            "average": 0,
            "published": 0,
            "pending": 0,
            "hidden": 0,
        },
        "count": result.get("count", 0),
        "page": result.get("page", 1),
        "pageSize": result.get("page_size", 20),
        "totalPages": result.get("total_pages", 0),
        "nextPage": result.get("next_page"),
        "previousPage": result.get("previous_page"),
        "reviews": [_admin_review_contract(item) for item in result.get("reviews", [])],
    }


def _frontend_relocation_status(item):
    raw_status = (item.get("status") or "").upper()
    if raw_status == "WAITING_STUDENT":
        return "waiting_student"
    if raw_status == "PENDING":
        if (item.get("target_student_response") or "").upper() == "ACCEPTED":
            return "pending_admin"
        return "pending"
    return {
        "APPROVED": "approved",
        "REJECTED": "rejected",
        "CANCELLED": "cancelled",
    }.get(raw_status, raw_status.lower())


def _student_relocation_contract(item, *, direction=None):
    requester = item.get("requester") or {}
    current = item.get("current_location") or {}
    target = item.get("target_location") or {}

    return {
        "id": int(item["id"]),
        "direction": (direction or item.get("direction") or "SENT").lower(),
        "status": _frontend_relocation_status(item),
        "targetBedStatus": "occupied" if item.get("target_reservation_id") else "available",
        "student": {
            "id": int(requester.get("user_id") or 0),
            "name": " ".join(
                part for part in (
                    requester.get("first_name"),
                    requester.get("last_name"),
                ) if part
            ).strip(),
            "studentNumber": requester.get("student_number") or "",
            "avatar": requester.get("avatar"),
        },
        "currentLocation": {
            "bedId": current.get("bed_id"),
            "roomId": current.get("room_id"),
            "building": current.get("building") or "",
            "roomNumber": str(current.get("room_number") or ""),
            "floor": current.get("floor_number"),
            "bedLabel": f"تخت {current.get('bed_number') or ''}".strip(),
        },
        "targetLocation": {
            "bedId": target.get("bed_id"),
            "roomId": target.get("room_id"),
            "building": target.get("building") or "",
            "roomNumber": str(target.get("room_number") or ""),
            "floor": target.get("floor_number"),
            "bedLabel": f"تخت {target.get('bed_number') or ''}".strip(),
        },
        "description": item.get("reason") or "",
        "createdAt": _iso_value(item.get("created_at")),
        "updatedAt": _iso_value(item.get("updated_at")),
        "requestedMoveDate": _iso_value(item.get("requested_move_date")),
        "adminNote": item.get("decision_note"),
        "targetStudentNote": item.get("target_student_note"),
        "targetStudentResponse": (item.get("target_student_response") or "").lower(),
    }


def _admin_relocation_contract(item):
    requester = item.get("requester") or {}
    current = item.get("current_location") or {}
    target = item.get("target_location") or {}
    name = " ".join(
        part for part in (
            requester.get("first_name"),
            requester.get("last_name"),
        ) if part
    ).strip()
    return {
        "id": int(item["id"]),
        "student": {
            "id": int(requester.get("user_id") or 0),
            "name": name,
            "studentNumber": requester.get("student_number") or "",
            "phone": requester.get("phone_number") or "",
            "avatar": requester.get("avatar"),
        },
        "currentRoom": {
            "roomId": current.get("room_id"),
            "building": current.get("building") or "",
            "roomNumber": str(current.get("room_number") or ""),
            "floor": current.get("floor_number"),
            "bedNumber": current.get("bed_number"),
        },
        "targetRoom": {
            "roomId": target.get("room_id"),
            "building": target.get("building") or "",
            "roomNumber": str(target.get("room_number") or ""),
            "floor": target.get("floor_number"),
            "bedNumber": target.get("bed_number"),
        },
        "reason": item.get("reason") or "",
        "description": item.get("reason") or "",
        "status": (item.get("status") or "").lower(),
        "adminNote": item.get("decision_note"),
        "targetStudentNote": item.get("target_student_note"),
        "createdAt": _timestamp_millis(item.get("created_at")),
        "reviewedAt": _timestamp_millis(item.get("reviewed_at")),
    }



class StudentRelocationRequestListCreateView(APIView):
    """List and create relocation requests for the authenticated student."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = RelocationRequestListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_student_relocation_requests(
                user_id=request.user.id,
                direction_filter=filters["direction"],
                status_filter=filters["status"],
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while listing student relocation requests.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت درخواست‌های جابه‌جایی.",
                    "code": "relocation_requests_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        requests = [
            _student_relocation_contract(item)
            for item in result["relocation_requests"]
        ]
        return Response(
            {
                "success": True,
                "message": "درخواست‌های جابه‌جایی با موفقیت دریافت شدند.",
                "code": "relocation_requests_retrieved",
                "count": result["count"],
                "page": result["page"],
                "pageSize": result["page_size"],
                "totalPages": result["total_pages"],
                "nextPage": result["next_page"],
                "previousPage": result["previous_page"],
                "requests": requests,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RelocationRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            item = create_relocation_request(
                user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating a student relocation request.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت درخواست جابه‌جایی.",
                    "code": "relocation_request_creation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "درخواست جابه‌جایی با موفقیت ثبت شد.",
                "code": "relocation_request_created",
                "request": _student_relocation_contract(item, direction="sent"),
            },
            status=status.HTTP_201_CREATED,
        )


class StudentRelocationRequestRespondView(APIView):
    """Accept or reject a request addressed to the authenticated student."""

    permission_classes = [IsStudent]

    def post(self, request, relocation_request_id):
        serializer = RelocationRequestRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            item = respond_to_relocation_request(
                user_id=request.user.id,
                relocation_request_id=relocation_request_id,
                response=data["response"],
                note=data.get("note"),
            )
        except DatabaseError:
            logger.exception("Database error while responding to a relocation request.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت پاسخ درخواست جابه‌جایی.",
                    "code": "relocation_request_response_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        message = (
            "موافقت شما ثبت شد و درخواست برای بررسی مدیر ارسال شد."
            if data["response"] == "ACCEPT"
            else "عدم موافقت شما ثبت شد و درخواست رد شد."
        )
        return Response(
            {
                "success": True,
                "message": message,
                "code": "relocation_request_responded",
                "request": _student_relocation_contract(item, direction="received"),
            },
            status=status.HTTP_200_OK,
        )


class StudentRelocationRequestCancelView(APIView):
    """Cancel a request created by the authenticated student."""

    permission_classes = [IsStudent]

    def post(self, request, relocation_request_id):
        try:
            item = cancel_student_relocation_request(
                user_id=request.user.id,
                relocation_request_id=relocation_request_id,
            )
        except DatabaseError:
            logger.exception("Database error while cancelling a student relocation request.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در لغو درخواست جابه‌جایی.",
                    "code": "relocation_request_cancellation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "درخواست جابه‌جایی با موفقیت لغو شد.",
                "code": "relocation_request_cancelled",
                "request": _student_relocation_contract(item, direction="sent"),
            },
            status=status.HTTP_200_OK,
        )


class OrganizationRelocationRequestListView(APIView):
    """List relocation requests requiring or having had an admin decision."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id):
        serializer = OrganizationRelocationRequestListQuerySerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_organization_relocation_requests(
                organization_id=organization_id,
                status_filter=filters["status"],
                page=filters["page"],
                page_size=filters["page_size"],
                search=filters.get("search", ""),
            )
        except DatabaseError:
            logger.exception("Database error while listing organization relocation requests.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت درخواست‌های جابه‌جایی مجموعه.",
                    "code": "organization_relocation_requests_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        transfers = [
            _admin_relocation_contract(item)
            for item in result["relocation_requests"]
        ]
        return Response(
            {
                "success": True,
                "message": "درخواست‌های جابه‌جایی مجموعه با موفقیت دریافت شدند.",
                "code": "organization_relocation_requests_retrieved",
                "count": result["count"],
                "page": result["page"],
                "pageSize": result["page_size"],
                "totalPages": result["total_pages"],
                "nextPage": result["next_page"],
                "previousPage": result["previous_page"],
                "transfers": transfers,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationRelocationRequestReviewView(APIView):
    """Allow the organization admin to approve or reject a relocation request."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, relocation_request_id):
        serializer = OrganizationRelocationRequestReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            item = review_relocation_request(
                organization_id=organization_id,
                relocation_request_id=relocation_request_id,
                actor_user_id=request.user.id,
                action=data["action"],
                decision_note=data.get("decision_note"),
            )
        except DatabaseError:
            logger.exception("Database error while reviewing organization relocation request.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در بررسی درخواست جابه‌جایی.",
                    "code": "organization_relocation_request_review_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        message = (
            "درخواست جابه‌جایی با موفقیت تأیید شد و رزرو جدید ثبت شد."
            if data["action"] == "APPROVE"
            else "درخواست جابه‌جایی با موفقیت رد شد."
        )
        return Response(
            {
                "success": True,
                "message": message,
                "code": "organization_relocation_request_reviewed",
                "transfer": _admin_relocation_contract(item),
            },
            status=status.HTTP_200_OK,
        )


class StudentRoomReviewCreateView(APIView):
    """Create a pending room review for the authenticated student's active stay."""

    permission_classes = [IsStudent]

    def post(self, request):
        serializer = RoomReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            review = create_room_review(
                user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating a room review.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت نظر اتاق.",
                    "code": "room_review_creation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "نظر شما با موفقیت ثبت شد و پس از بررسی مدیر منتشر خواهد شد.",
                "code": "room_review_created",
                "review": _room_review_created_contract(review),
            },
            status=status.HTTP_201_CREATED,
        )


class StudentReviewCreateView(APIView):
    """Create a moderated review about a current or former roommate."""

    permission_classes = [IsStudent]

    def post(self, request):
        serializer = StudentReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            review = create_student_review(
                user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating a student review.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت نظر درباره دانشجو.",
                    "code": "student_review_creation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "نظر شما با موفقیت ثبت شد و پس از بررسی مدیر منتشر خواهد شد.",
                "code": "student_review_created",
                "review": _student_review_created_contract(review),
            },
            status=status.HTTP_201_CREATED,
        )


class OrganizationReviewListView(APIView):
    """List room and student reviews for the admin's own organization."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id):
        serializer = OrganizationReviewListQuerySerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_organization_reviews(
                organization_id=organization_id,
                review_type=filters["type"],
                status_filter=filters["status"],
                rating=filters.get("rating"),
                search=filters.get("search", ""),
                page=filters["page"],
                page_size=filters["page_size"],
                sort_by=filters["sort_by"],
            )
        except DatabaseError:
            logger.exception("Database error while listing organization reviews.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت نظرات مجموعه.",
                    "code": "organization_reviews_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "فهرست نظرات مجموعه با موفقیت دریافت شد.",
                "code": "organization_reviews_retrieved",
                **_admin_reviews_contract(result),
            },
            status=status.HTTP_200_OK,
        )


class OrganizationReviewModerationView(APIView):
    """Publish, hide, or return one review to pending for an organization."""

    permission_classes = [IsOrganizationAdmin]

    def patch(self, request, organization_id, review_type, review_id):
        serializer = OrganizationReviewModerationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            review = update_review_moderation(
                organization_id=organization_id,
                review_type={"room": "ROOM", "person": "STUDENT"}.get(review_type.lower(), review_type),
                review_id=review_id,
                status=data["status"],
                actor_user_id=request.user.id,
                moderation_note=data.get("moderation_note"),
            )
        except DatabaseError:
            logger.exception("Database error while updating review moderation.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در تغییر وضعیت انتشار نظر.",
                    "code": "review_moderation_update_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "وضعیت نظر با موفقیت به‌روزرسانی شد.",
                "code": "review_moderation_updated",
                "review": _admin_review_contract(review) if review else None,
            },
            status=status.HTTP_200_OK,
        )


class StudentPublishedRoomReviewsView(APIView):
    """Return published reviews and rating statistics for one room."""

    permission_classes = [IsStudent]

    def get(self, request, room_id):
        serializer = PublishedReviewsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_published_room_reviews(
                user_id=request.user.id,
                room_id=room_id,
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while retrieving published room reviews.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت نظرات منتشرشده اتاق.",
                    "code": "published_room_reviews_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "نظرات منتشرشده اتاق با موفقیت دریافت شدند.",
                "code": "published_room_reviews_retrieved",
                **_published_room_reviews_contract(result),
            },
            status=status.HTTP_200_OK,
        )


class StudentMyPublishedReviewsView(APIView):
    """Return published reviews received by the authenticated student."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = PublishedReviewsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_published_student_reviews(
                requester_user_id=request.user.id,
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while retrieving the student's published reviews.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت نظرات منتشرشده درباره شما.",
                    "code": "my_published_reviews_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "نظرات منتشرشده درباره شما با موفقیت دریافت شدند.",
                "code": "my_published_reviews_retrieved",
                **_student_received_reviews_contract(result),
            },
            status=status.HTTP_200_OK,
        )


class StudentPublishedReviewsByStudentView(APIView):
    """Return published reviews about another student in the same organization."""

    permission_classes = [IsStudent]

    def get(self, request, student_id):
        serializer = PublishedReviewsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data

        try:
            result = get_published_student_reviews(
                requester_user_id=request.user.id,
                target_student_user_id=student_id,
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while retrieving another student's published reviews.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت نظرات منتشرشده دانشجو.",
                    "code": "student_published_reviews_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "نظرات منتشرشده دانشجو با موفقیت دریافت شدند.",
                "code": "student_published_reviews_retrieved",
                **_student_received_reviews_contract(result),
            },
            status=status.HTTP_200_OK,
        )

class AIRecommendationsThrottle(UserRateThrottle):
    """Limit expensive external AI calls per authenticated student."""

    scope = "ai_matching_recommendations"


class StudentAIRecommendationsView(APIView):
    """Return the five best rooms and anonymous roommate compatibility scores."""

    permission_classes = [IsStudent]
    throttle_classes = [AIRecommendationsThrottle]

    def get_throttles(self):
        # GET only reads the saved database result; only the expensive POST
        # operation consumes the dedicated AI-generation rate limit.
        if self.request.method == "POST":
            return super().get_throttles()
        return []

    def get(self, request):
        try:
            result = get_saved_ai_recommendations(user_id=request.user.id)
        except NotFound as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc.detail),
                    "code": "ai_matching_recommendations_not_found",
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
            logger.exception("Database error while retrieving saved AI recommendations.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت پیشنهادهای ذخیره‌شده هوشمند.",
                    "code": "ai_matching_saved_results_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "آخرین پیشنهادهای هوشمند ذخیره‌شده با موفقیت دریافت شدند.",
                "code": "ai_matching_recommendations_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = AIRecommendationsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = generate_ai_recommendations(
                user_id=request.user.id,
                introduction=serializer.validated_data["introduction"],
            )
        except AIProviderError as exc:
            logger.warning("AI recommendation provider failure: %s", str(exc))
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "code": "ai_matching_provider_unavailable",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except DatabaseError:
            logger.exception("Database error while preparing AI matching candidates.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات لازم برای پیشنهاد هوشمند.",
                    "code": "ai_matching_data_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "پیشنهادهای هوشمند اتاق و هم‌اتاقی با موفقیت تولید شدند.",
                "code": "ai_matching_recommendations_generated",
                **result,
            },
            status=status.HTTP_200_OK,
        )
