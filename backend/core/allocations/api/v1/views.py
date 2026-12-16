import logging

from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from students.permissions import IsStudent
from tenants.permissions import IsOrganizationAdmin
from allocations.services import (
    create_bed_reservation,
    get_organization_bed_reservations,
    review_bed_reservation,
    get_student_bed_reservations,
    cancel_bed_reservation,
)
from .serializers import (
    BedReservationCreateSerializer,
    OrganizationBedReservationListQuerySerializer,
    BedReservationReviewSerializer,
    StudentBedReservationListQuerySerializer,
)

logger = logging.getLogger(__name__)


class StudentBedReservationCreateView(APIView):
    """List the authenticated student's reservations and create new requests."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = StudentBedReservationListQuerySerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data
        try:
            result = get_student_bed_reservations(
                user_id=request.user.id,
                status_filter=filters["status"],
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while listing the student's bed reservations.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت درخواست‌های رزرو شما.",
                    "code": "student_bed_reservations_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "درخواست‌های رزرو شما با موفقیت دریافت شدند.",
                "code": "student_bed_reservations_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = BedReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reservation = create_bed_reservation(
                user_id=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating a student bed reservation.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت درخواست رزرو تخت.",
                    "code": "bed_reservation_creation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "درخواست رزرو تخت با موفقیت برای مدیریت ارسال شد.",
                "code": "bed_reservation_created",
                "reservation": reservation,
            },
            status=status.HTTP_201_CREATED,
        )


class OrganizationBedReservationListView(APIView):
    """List reservation requests for the admin's own organization."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id):
        serializer = OrganizationBedReservationListQuerySerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data
        try:
            result = get_organization_bed_reservations(
                organization_id=organization_id,
                status_filter=filters["status"],
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while listing organization bed reservations.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت درخواست‌های رزرو.",
                    "code": "bed_reservations_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "درخواست‌های رزرو با موفقیت دریافت شدند.",
                "code": "bed_reservations_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationBedReservationReviewView(APIView):
    """Approve or reject a pending reservation for the admin's organization."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, reservation_id):
        serializer = BedReservationReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            reservation = review_bed_reservation(
                organization_id=organization_id,
                reservation_id=reservation_id,
                actor_user_id=request.user.id,
                action=data["action"],
                decision_note=data.get("decision_note"),
            )
        except DatabaseError:
            logger.exception("Database error while reviewing a bed reservation.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت تصمیم درخواست رزرو.",
                    "code": "bed_reservation_review_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        message = (
            "درخواست رزرو با موفقیت تأیید شد."
            if reservation["status"] == "APPROVED"
            else "درخواست رزرو با موفقیت رد شد."
        )
        return Response(
            {
                "success": True,
                "message": message,
                "code": "bed_reservation_reviewed",
                "reservation": reservation,
            },
            status=status.HTTP_200_OK,
        )



class StudentBedReservationCancelView(APIView):
    """Allow a student to cancel their own pending reservation request."""

    permission_classes = [IsStudent]

    def post(self, request, reservation_id):
        try:
            reservation = cancel_bed_reservation(
                user_id=request.user.id,
                reservation_id=reservation_id,
            )
        except DatabaseError:
            logger.exception("Database error while cancelling a student bed reservation.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در لغو درخواست رزرو.",
                    "code": "bed_reservation_cancellation_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "درخواست رزرو با موفقیت لغو شد.",
                "code": "bed_reservation_cancelled",
                "reservation": reservation,
            },
            status=status.HTTP_200_OK,
        )
