import logging

from django.db import DatabaseError

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import IsOrganizationAdmin
from students.permissions import IsStudent
from .serializers import StudentCreateSerializer, StudentListQuerySerializer , StudentProfileUpdateSerializer

from students.permissions import IsStudent
from students.services import (
    get_student_profile,
    save_student_profile,
    create_student,
    get_organization_students
)

logger = logging.getLogger(__name__)


class StudentCreateView(APIView):
    """
    Create a student inside an organization.
    Only active organization administrators can access this endpoint.
    """

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id):

        # 1. Validate input data.
        serializer = StudentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # 2. Create student account and registry record.
        try:
            student = create_student(
                organization_id=organization_id,
                created_by=request.user.id,
                data=serializer.validated_data,
            )

        except DatabaseError:
            logger.exception(
                "Database error while creating student."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت اطلاعات دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return safe student information.
        student_response = {
            key: value
            for key, value in student.items()
            if key != "username"
        }

        return Response(
            {
                "success": True,
                "message": "دانشجو با موفقیت ثبت شد.",
                "code": "student_created",
                "student": student_response,
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request, organization_id):
        query_serializer = StudentListQuerySerializer(
            data=request.query_params
        )

        if not query_serializer.is_valid():
            return Response(
                query_serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = get_organization_students(
                organization_id=organization_id,
                page=query_serializer.validated_data["page"],
                page_size=query_serializer.validated_data["page_size"]
            )

            return Response(result, status=status.HTTP_200_OK)

        except DatabaseError:
            logger.exception("Database error while retrieving organization students")
            return Response(
                {"detail": "خطا در دریافت فهرست دانشجویان."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StudentProfileView(APIView):
    """
    Retrieve, complete and update the authenticated student's profile.
    """

    permission_classes = [IsStudent]
    allow_incomplete_student_profile = True

    def get(self, request):
        """
        Retrieve the current student's profile.
        """

        try:
            result = get_student_profile(
                user_id=request.user.id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving student profile."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت پروفایل دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "پروفایل دانشجو با موفقیت دریافت شد.",
                "code": "student_profile_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request):
        """
        Complete the required student profile fields.
        """

        return self._save_profile(
            request=request,
            partial=False,
        )

    def patch(self, request):
        """
        Partially update the student profile.
        """

        return self._save_profile(
            request=request,
            partial=True,
        )

    def _save_profile(self, request, partial):
        """
        Validate and persist student profile data.
        """

        serializer = StudentProfileUpdateSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            result = save_student_profile(
                user_id=request.user.id,
                profile_data=validated_data.get(
                    "profile",
                    {},
                ),
                lifestyle_data=validated_data.get(
                    "lifestyle",
                    {},
                ),
            )

        except DatabaseError:
            logger.exception(
                "Database error while saving student profile."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ذخیره اطلاعات پروفایل.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": (
                    "اطلاعات پروفایل با موفقیت تکمیل شد."
                    if result["profile_completion"]["is_completed"]
                    else "اطلاعات پروفایل ذخیره شد؛ هنوز تکمیل نشده است."
                ),
                "code": "student_profile_saved",
                **result,
            },
            status=status.HTTP_200_OK,
        )
