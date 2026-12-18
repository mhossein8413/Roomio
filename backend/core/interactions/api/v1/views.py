import logging

from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from students.permissions import IsStudent
from tenants.permissions import IsOrganizationAdmin
from interactions.services import (
    create_relocation_request,
    get_student_relocation_requests,
    respond_to_relocation_request,
    get_organization_relocation_requests,
    review_relocation_request,
)
from .serializers import (
    RelocationRequestCreateSerializer,
    RelocationRequestListQuerySerializer,
    RelocationRequestRespondSerializer,
    OrganizationRelocationRequestListQuerySerializer,
    OrganizationRelocationRequestReviewSerializer,
)

logger = logging.getLogger(__name__)


class StudentRelocationRequestListCreateView(APIView):
    """List the student's relocation requests and create a new request."""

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

        return Response(
            {
                "success": True,
                "message": "درخواست‌های جابه‌جایی با موفقیت دریافت شدند.",
                "code": "relocation_requests_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RelocationRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            relocation_request = create_relocation_request(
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
                "relocation_request": relocation_request,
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
            relocation_request = respond_to_relocation_request(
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
                "relocation_request": relocation_request,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationRelocationRequestListView(APIView):
    """List relocation requests for the authenticated admin's organization."""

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

        return Response(
            {
                "success": True,
                "message": "درخواست‌های جابه‌جایی مجموعه با موفقیت دریافت شدند.",
                "code": "organization_relocation_requests_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationRelocationRequestReviewView(APIView):
    """Allow an organization admin to approve or reject a pending relocation."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, relocation_request_id):
        serializer = OrganizationRelocationRequestReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            relocation_request = review_relocation_request(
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
                "relocation_request": relocation_request,
            },
            status=status.HTTP_200_OK,
        )
