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
    get_organization_bed_reservation_detail,
    review_bed_reservation,
    get_student_bed_reservations,
    cancel_bed_reservation,
    cancel_organization_bed_reservation,
)
from .serializers import (
    BedReservationCreateSerializer,
    OrganizationBedReservationListQuerySerializer,
    BedReservationReviewSerializer,
    StudentBedReservationListQuerySerializer,
    OrganizationBedReservationCancelSerializer,
)

logger = logging.getLogger(__name__)


class StudentBedReservationCreateView(APIView):
    """List the authenticated student's reservations and create requests."""

    permission_classes = [IsStudent]

    def get(self, request):
        serializer = StudentBedReservationListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data
        try:
            result = get_student_bed_reservations(
                user_id=request.user.id,
                status_filter=filters["status"].upper(),
                page=filters["page"],
                page_size=filters["page_size"],
            )
        except DatabaseError:
            logger.exception("Database error while listing the student's bed reservations.")
            return Response(
                {"success": False, "message": "خطا در دریافت درخواست‌های رزرو شما.", "code": "student_bed_reservations_retrieval_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "درخواست‌های رزرو شما با موفقیت دریافت شدند.", "code": "student_bed_reservations_retrieved", **result},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = BedReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reservation = create_bed_reservation(user_id=request.user.id, data=serializer.validated_data)
        except DatabaseError:
            logger.exception("Database error while creating a student bed reservation.")
            return Response(
                {"success": False, "message": "خطا در ثبت درخواست رزرو تخت.", "code": "bed_reservation_creation_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "درخواست رزرو تخت با موفقیت برای مدیریت ارسال شد.", "code": "bed_reservation_created", "reservation": reservation},
            status=status.HTTP_201_CREATED,
        )


class OrganizationBedReservationListView(APIView):
    """List reservations scoped to the active administrator's organization."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id):
        serializer = OrganizationBedReservationListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filters = serializer.validated_data
        try:
            result = get_organization_bed_reservations(
                organization_id=organization_id,
                status_filter=filters["status"].upper(),
                page=filters["page"],
                page_size=filters["page_size"],
                search=filters.get("search"),
            )
        except DatabaseError:
            logger.exception("Database error while listing organization bed reservations.")
            return Response(
                {"success": False, "message": "خطا در دریافت درخواست‌های رزرو.", "code": "bed_reservations_retrieval_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "درخواست‌های رزرو با موفقیت دریافت شدند.", "code": "bed_reservations_retrieved", **result},
            status=status.HTTP_200_OK,
        )


class OrganizationBedReservationDetailView(APIView):
    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id, reservation_id):
        try:
            reservation = get_organization_bed_reservation_detail(
                organization_id=organization_id,
                reservation_id=reservation_id,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving organization reservation detail.")
            return Response(
                {"success": False, "message": "خطا در دریافت جزئیات رزرو.", "code": "bed_reservation_detail_retrieval_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "جزئیات رزرو با موفقیت دریافت شد.", "code": "organization_bed_reservation_retrieved", "reservation": reservation},
            status=status.HTTP_200_OK,
        )


class OrganizationBedReservationReviewView(APIView):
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
                {"success": False, "message": "خطا در ثبت تصمیم درخواست رزرو.", "code": "bed_reservation_review_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        message = "درخواست رزرو با موفقیت تأیید شد." if reservation["status"] == "approved" else "درخواست رزرو با موفقیت رد شد."
        return Response(
            {"success": True, "message": message, "code": "bed_reservation_reviewed", "reservation": reservation},
            status=status.HTTP_200_OK,
        )


class StudentBedReservationCancelView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, reservation_id):
        try:
            reservation = cancel_bed_reservation(user_id=request.user.id, reservation_id=reservation_id)
        except DatabaseError:
            logger.exception("Database error while cancelling the student's bed reservation.")
            return Response(
                {"success": False, "message": "خطا در لغو درخواست رزرو.", "code": "bed_reservation_cancellation_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "درخواست رزرو با موفقیت لغو شد.", "code": "bed_reservation_cancelled", "reservation": reservation},
            status=status.HTTP_200_OK,
        )


class OrganizationBedReservationCancelView(APIView):
    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, reservation_id):
        serializer = OrganizationBedReservationCancelSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        try:
            reservation = cancel_organization_bed_reservation(
                organization_id=organization_id,
                reservation_id=reservation_id,
                actor_user_id=request.user.id,
                cancellation_reason=serializer.validated_data.get("cancellationReason"),
            )
        except DatabaseError:
            logger.exception("Database error while cancelling an organization bed reservation.")
            return Response(
                {"success": False, "message": "خطا در لغو رزرو توسط مدیر مجموعه.", "code": "organization_bed_reservation_cancellation_failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"success": True, "message": "رزرو با موفقیت توسط مدیر مجموعه لغو شد.", "code": "organization_bed_reservation_cancelled", "reservation": reservation},
            status=status.HTTP_200_OK,
        )
