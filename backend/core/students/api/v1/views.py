import json
import logging
import uuid

from pathlib import PurePosixPath

from PIL import Image

from django.core.files.storage import default_storage
from django.db import DatabaseError

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import (
    JSONParser,
    FormParser,
    MultiPartParser,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import IsOrganizationAdmin
from students.permissions import IsStudent
from students.dashboard import get_student_dashboard

from .serializers import (
    StudentCreateSerializer,
    StudentListQuerySerializer,
    StudentProfileUpdateSerializer,
    StudentUpdateSerializer,
)

from students.services import (
    get_student_profile,
    save_student_profile,
    create_student,
    get_organization_students,
    get_organization_student,
    update_organization_student,
    delete_organization_student,
    unblock_organization_student,
)

logger = logging.getLogger(__name__)


class StudentDashboardView(APIView):
    """Return the authenticated student's dashboard summary."""

    permission_classes = [IsStudent]

    def get(self, request):
        try:
            result = get_student_dashboard(user_id=request.user.id)
        except DatabaseError:
            logger.exception("Database error while retrieving student dashboard.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت داشبورد دانشجو.",
                    "code": "student_dashboard_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        avatar_path = (result.get("user") or {}).get("avatarUrl")
        if avatar_path and not str(avatar_path).startswith(("http://", "https://")):
            try:
                result["user"]["avatarUrl"] = request.build_absolute_uri(
                    default_storage.url(avatar_path)
                )
            except Exception:
                logger.exception("Could not build student dashboard avatar URL.")
                result["user"]["avatarUrl"] = None

        return Response(
            {
                "success": True,
                "message": "داشبورد دانشجو با موفقیت دریافت شد.",
                "code": "student_dashboard_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class StudentCreateView(APIView):
    """Create and list students belonging to one organization."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id):
        serializer = StudentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            student = create_student(
                organization_id=organization_id,
                created_by=request.user.id,
                data=serializer.validated_data,
            )
        except DatabaseError:
            logger.exception("Database error while creating student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت اطلاعات دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "دانشجو با موفقیت ثبت شد.",
                "code": "student_created",
                "student": student,
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request, organization_id):
        query_serializer = StudentListQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        query = query_serializer.validated_data

        try:
            result = get_organization_students(
                organization_id=organization_id,
                page=query["page"],
                page_size=query["page_size"],
                search=query.get("search") or None,
                status=None if query.get("status") == "all" else query.get("status"),
                accommodation=(
                    None if query.get("accommodation") == "all"
                    else query.get("accommodation")
                ),
                gender=None if query.get("gender") == "all" else query.get("gender"),
            )
        except DatabaseError:
            logger.exception("Database error while retrieving organization students.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت فهرست دانشجویان.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "فهرست دانشجویان با موفقیت دریافت شد.",
                "code": "organization_students_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationStudentDetailView(APIView):
    """Retrieve, update or soft-delete a student registry record."""

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id, student_id):
        try:
            student = get_organization_student(
                organization_id=organization_id,
                student_id=student_id,
            )
        except DatabaseError:
            logger.exception("Database error while retrieving organization student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت جزئیات دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "جزئیات دانشجو با موفقیت دریافت شد.",
                "code": "organization_student_retrieved",
                "student": student,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, organization_id, student_id):
        serializer = StudentUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            student = update_organization_student(
                organization_id=organization_id,
                student_id=student_id,
                data=serializer.validated_data,
                actor_user_id=request.user.id,
                actor_role=request.user.role,
            )
        except DatabaseError:
            logger.exception("Database error while updating organization student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در ویرایش اطلاعات دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "اطلاعات دانشجو با موفقیت ویرایش شد.",
                "code": "organization_student_updated",
                "student": student,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, organization_id, student_id):
        try:
            result = delete_organization_student(
                organization_id=organization_id,
                student_id=student_id,
                actor_user_id=request.user.id,
                actor_role=request.user.role,
            )
        except DatabaseError:
            logger.exception("Database error while deleting organization student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در حذف دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": (
                    "دانشجو قبلاً حذف شده است."
                    if result["alreadyDeleted"]
                    else "دانشجو با موفقیت از مجموعه حذف شد."
                ),
                "code": (
                    "organization_student_already_deleted"
                    if result["alreadyDeleted"]
                    else "organization_student_deleted"
                ),
                **result,
            },
            status=status.HTTP_200_OK,
        )


class StudentProfileView(APIView):
    """
    Retrieve, complete and update the authenticated student's profile.
    Supports JSON and multipart image uploads through the same endpoint.
    """

    permission_classes = [IsStudent]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    allow_incomplete_student_profile = True

    PROFILE_IMAGE_EXTENSIONS = {
        "JPEG": "jpg",
        "PNG": "png",
        "WEBP": "webp",
    }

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

        self._make_profile_image_url_absolute(
            request=request,
            result=result,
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
        Can also be used for image-only uploads.
        """

        return self._save_profile(
            request=request,
            partial=True,
        )

    def _normalize_request_data(self, request):
        """
        Convert multipart JSON sections into Python dictionaries.

        Multipart fields:
            profile: JSON string
            lifestyle: JSON string
            profile_image: uploaded file
        """

        payload = {
            key: request.data.get(key)
            for key in request.data.keys()
        }

        for section in ("profile", "lifestyle"):
            value = payload.get(section)

            if isinstance(value, str):
                try:
                    parsed_value = json.loads(value)

                except json.JSONDecodeError:
                    raise ValidationError({
                        section: (
                            "محتوای این بخش باید یک JSON معتبر باشد."
                        )
                    })

                if not isinstance(parsed_value, dict):
                    raise ValidationError({
                        section: (
                            "محتوای این بخش باید یک شیء JSON باشد."
                        )
                    })

                payload[section] = parsed_value

        return payload

    def _get_profile_image_extension(self, uploaded_image):
        """
        Determine the extension from the actual image format,
        never from the client-provided filename.
        """

        try:
            uploaded_image.seek(0)

            with Image.open(uploaded_image) as image:
                image_format = image.format

        finally:
            uploaded_image.seek(0)

        extension = self.PROFILE_IMAGE_EXTENSIONS.get(
            image_format
        )

        if not extension:
            raise ValidationError({
                "profile_image": "فرمت تصویر پشتیبانی نمی‌شود."
            })

        return extension

    def _is_managed_profile_image(self, image_path):
        """
        Only delete files created by this profile-image upload flow.
        """

        if not isinstance(image_path, str):
            return False

        path = PurePosixPath(image_path)

        return (
            not path.is_absolute()
            and path.parts
            and path.parts[0] == "profile_images"
            and ".." not in path.parts
        )

    def _make_profile_image_url_absolute(self, request, result):
        """
        Convert stored relative media paths into absolute URLs.
        """

        profile = result.get("profile")

        if not isinstance(profile, dict):
            return

        image_path = profile.get("profile_image")

        if not image_path:
            return

        if isinstance(image_path, str) and image_path.startswith(
            ("http://", "https://")
        ):
            return

        profile["profile_image"] = request.build_absolute_uri(
            default_storage.url(image_path)
        )

    def _cleanup_new_image(self, image_path):
        """
        Remove a newly stored file if the database update fails.
        """

        if image_path:
            try:
                default_storage.delete(image_path)

            except Exception:
                logger.exception(
                    "Could not clean up an unused profile image."
                )

    def _save_profile(self, request, partial):
        """
        Validate and persist student profile data and optional image.
        """

        payload = self._normalize_request_data(request)

        serializer = StudentProfileUpdateSerializer(
            data=payload,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        profile_data = dict(
            validated_data.get("profile", {})
        )

        lifestyle_data = dict(
            validated_data.get("lifestyle", {})
        )

        uploaded_image = validated_data.get("profile_image")

        old_image_path = None
        new_image_path = None

        try:
            # 1. Read the old image path before replacing it.
            if uploaded_image:
                old_profile = get_student_profile(
                    user_id=request.user.id,
                )

                old_image_path = old_profile["profile"].get(
                    "profile_image"
                )

                # 2. Generate a safe server-side filename.
                extension = self._get_profile_image_extension(
                    uploaded_image
                )

                generated_name = (
                    f"profile_images/{uuid.uuid4().hex}.{extension}"
                )

                # 3. Store the uploaded image under MEDIA_ROOT.
                new_image_path = default_storage.save(
                    generated_name,
                    uploaded_image,
                )

                # 4. Save only its relative storage path in PostgreSQL.
                profile_data["profile_image"] = new_image_path

            # 5. Persist profile and lifestyle data.
            result = save_student_profile(
                user_id=request.user.id,
                profile_data=profile_data,
                lifestyle_data=lifestyle_data,
            )

        except DatabaseError:
            self._cleanup_new_image(new_image_path)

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

        except Exception:
            self._cleanup_new_image(new_image_path)
            raise

        # 6. Remove the old image after the new image was saved successfully.
        if (
            new_image_path
            and old_image_path
            and old_image_path != new_image_path
            and self._is_managed_profile_image(old_image_path)
        ):
            try:
                default_storage.delete(old_image_path)

            except Exception:
                logger.exception(
                    "Could not delete the previous profile image."
                )

        # 7. Return an absolute URL to the client.
        self._make_profile_image_url_absolute(
            request=request,
            result=result,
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
    
class OrganizationStudentBlockView(APIView):
    """Block a verified student account."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, student_id):
        from students.services import block_organization_student

        try:
            result = block_organization_student(
                organization_id=organization_id,
                student_id=student_id,
                actor_user_id=request.user.id,
                actor_role=request.user.role,
            )
            student = get_organization_student(
                organization_id=organization_id,
                student_id=student_id,
            )
        except DatabaseError:
            logger.exception("Database error while blocking organization student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در مسدودسازی حساب دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": (
                    "حساب دانشجو قبلاً مسدود شده است."
                    if result["already_blocked"]
                    else "حساب دانشجو با موفقیت مسدود شد."
                ),
                "code": (
                    "student_already_blocked"
                    if result["already_blocked"]
                    else "student_blocked"
                ),
                "student": student,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationStudentUnblockView(APIView):
    """Unblock a previously verified student account."""

    permission_classes = [IsOrganizationAdmin]

    def post(self, request, organization_id, student_id):
        try:
            result = unblock_organization_student(
                organization_id=organization_id,
                student_id=student_id,
                actor_user_id=request.user.id,
                actor_role=request.user.role,
            )
            student = get_organization_student(
                organization_id=organization_id,
                student_id=student_id,
            )
        except DatabaseError:
            logger.exception("Database error while unblocking organization student.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در رفع مسدودی حساب دانشجو.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": (
                    "حساب دانشجو از قبل فعال بوده است."
                    if result["alreadyActive"]
                    else "مسدودی حساب دانشجو با موفقیت رفع شد."
                ),
                "code": (
                    "student_already_active"
                    if result["alreadyActive"]
                    else "student_unblocked"
                ),
                "student": student,
            },
            status=status.HTTP_200_OK,
        )

