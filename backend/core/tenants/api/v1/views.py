import logging

from django.db import DatabaseError

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.services import (
    create_organization,
    get_organizations,
    create_organization_admin,
    get_organization_admins,
    get_organization_admin_detail,
    get_organization_detail,
    update_organization,
    update_organization_admin,
    update_organization_admin_status,
    update_organization_status,
    get_organization_distribution,
    get_super_admin_activity_logs,
    get_organization_dashboard_stats,
)

from .serializers import (
    OrganizationSerializer,
    OrganizationAdminCreateSerializer,
    OrganizationAdminUpdateSerializer,
    OrganizationPaginationSerializer,
    SuperAdminActivityLogsResponseSerializer,
    OrganizationAdminStatusSerializer,
    OrganizationStatusSerializer,
)
from tenants.permissions import (
    IsSuperAdmin,
    IsOrganizationAdmin,
)

from rest_framework.exceptions import ValidationError

logger = logging.getLogger(__name__)


class OrganizationListCreateView(APIView):
    """
    List organizations and create a new organization.
    Only SUPER_ADMIN can access these endpoints.
    """

    permission_classes = [IsSuperAdmin]

    
    def get(self, request):
        """
        GET: Retrieve paginated organizations.
        """

        # 1. Validate pagination parameters.
        pagination_serializer = OrganizationPaginationSerializer(
            data=request.query_params
        )

        pagination_serializer.is_valid(raise_exception=True)

        pagination_data = pagination_serializer.validated_data

        # 2. Retrieve organizations.
        try:
            result = get_organizations(
                page=pagination_data["page"],
                page_size=pagination_data["page_size"],
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organizations."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات مجموعه‌ها.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return paginated response.
        return Response(
            {
                "success": True,
                "message": "فهرست مجموعه‌ها با موفقیت دریافت شد.",
                "code": "organizations_retrieved",
                "count": result["count"],
                "page": result["page"],
                "page_size": result["page_size"],
                "total_pages": result["total_pages"],
                "next_page": result["next_page"],
                "previous_page": result["previous_page"],
                "organizations": result["organizations"],
            },
            status=status.HTTP_200_OK,
        )


    def post(self, request):
        """
        POST: Create a new organization.
        """

        serializer = OrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            organization = create_organization(
            data=serializer.validated_data,
            created_by=request.user.id,
            actor_role=request.user.role,
            )

        except DatabaseError:
            logger.exception(
                "Database error while creating organization."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت مجموعه جدید.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "مجموعه جدید با موفقیت ثبت شد.",
                "code": "organization_created",
                "organization": organization,
            },
            status=status.HTTP_201_CREATED,
        )


logger = logging.getLogger(__name__)


class OrganizationAdminCreateView(APIView):
    """
    Create an administrator for a specific organization.
    Only SUPER_ADMIN can create organization administrators.
    """

    permission_classes = [IsSuperAdmin]

    def post(self, request, organization_id):
        # 1. Validate input data.
        serializer = OrganizationAdminCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        # 2. Create user and organization membership.
        try:
            result = create_organization_admin(
            organization_id=organization_id,
            data=serializer.validated_data,
            assigned_by=request.user.id,
            actor_role=request.user.role,
            )

        except DatabaseError:
            logger.exception(
                "Database error while creating organization admin."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ثبت مدیر مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return created account and membership.
        return Response(
            {
                "success": True,
                "message": "مدیر مجموعه با موفقیت ایجاد شد.",
                "code": "organization_admin_created",
                "admin": result["admin"],
                "membership": result["membership"],
                "must_change_password": True,
                "initial_password_note": (
                    "کد ملی واردشده به‌عنوان رمز عبور اولیه است. "
                    "مدیر باید در اولین ورود آن را تغییر دهد."
                ),
            },
            status=status.HTTP_201_CREATED,
        )

    
    def get(self, request, organization_id):
        """
        GET: Retrieve administrators assigned to an organization.
        """

        try:
            result = get_organization_admins(
                organization_id=organization_id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization admins."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت مدیران مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "فهرست مدیران مجموعه با موفقیت دریافت شد.",
                "code": "organization_admins_retrieved",
                "organization": result["organization"],
                "count": len(result["admins"]),
                "admins": result["admins"],
            },
            status=status.HTTP_200_OK,
        )

    
class OrganizationAdminDetailView(APIView):
    """
    Retrieve one administrator's details within an organization.
    Only SUPER_ADMIN can access this endpoint.
    """

    permission_classes = [IsSuperAdmin]

    def get(self, request, organization_id, admin_id):
        try:
            result = get_organization_admin_detail(
                organization_id=organization_id,
                admin_id=admin_id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization admin detail."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات مدیر مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "اطلاعات مدیر مجموعه با موفقیت دریافت شد.",
                "code": "organization_admin_retrieved",
                "organization": result["organization"],
                "admin": result["admin"],
            },
            status=status.HTTP_200_OK,
        )

    
    def patch(self, request, organization_id, admin_id):
        """
        Partially update an organization administrator.
        Only SUPER_ADMIN can access this endpoint.
        """

        # 1. Validate request data.
        serializer = OrganizationAdminUpdateSerializer(
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        # 2. Update administrator information.
        try:
            admin = update_organization_admin(
            organization_id=organization_id,
            admin_id=admin_id,
            data=serializer.validated_data,
            actor_user_id=request.user.id,
            actor_role=request.user.role

            )

        except DatabaseError:
            logger.exception(
                "Database error while updating organization admin."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ویرایش اطلاعات مدیر مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return updated administrator.
        return Response(
            {
                "success": True,
                "message": "اطلاعات مدیر مجموعه با موفقیت ویرایش شد.",
                "code": "organization_admin_updated",
                "admin": admin,
            },
            status=status.HTTP_200_OK,
        )
    
class OrganizationDetailView(APIView):
    """
    Retrieve details of a specific organization.
    Only SUPER_ADMIN can access this endpoint.
    """

    permission_classes = [IsSuperAdmin]

    def get(self, request, organization_id):
        try:
            organization = get_organization_detail(
                organization_id=organization_id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization details."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "اطلاعات مجموعه با موفقیت دریافت شد.",
                "code": "organization_retrieved",
                "organization": organization,
            },
            status=status.HTTP_200_OK,
        )

    
    def patch(self, request, organization_id):
        """
        Partially update an existing organization.
        Only SUPER_ADMIN can update organizations.
        """

        # 1. Validate request data.
        serializer = OrganizationSerializer(
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        if not serializer.validated_data:
            return Response(
                {
                    "success": False,
                    "message": "حداقل یک فیلد برای ویرایش ارسال کنید.",
                    "code": "empty_update",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Update organization.
        try:
            organization = update_organization(
            organization_id=organization_id,
            data=serializer.validated_data,
            actor_user_id=request.user.id,
            actor_role=request.user.role,
            )

        except DatabaseError:
            logger.exception(
                "Database error while updating organization."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ویرایش اطلاعات مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return updated organization.
        return Response(
            {
                "success": True,
                "message": "اطلاعات مجموعه با موفقیت ویرایش شد.",
                "code": "organization_updated",
                "organization": organization,
            },
            status=status.HTTP_200_OK,
        )

class OrganizationStatusView(APIView):
    """
    Activate or deactivate an organization.
    Only SUPER_ADMIN can access this endpoint.
    """

    permission_classes = [IsSuperAdmin]

    def patch(self, request, organization_id):

        # 1. Validate request data.
        serializer = OrganizationStatusSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        # 2. Update organization status.
        try:
            organization = update_organization_status(
                organization_id=organization_id,
                is_active=serializer.validated_data["is_active"],
                actor_user_id=request.user.id,
                actor_role=request.user.role,
            )

        except DatabaseError:
            logger.exception(
                "Database error while updating organization status."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در تغییر وضعیت مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return updated organization.
        return Response(
            {
                "success": True,
                "message": (
                    "مجموعه با موفقیت فعال شد."
                    if organization["is_active"]
                    else "مجموعه با موفقیت غیرفعال شد."
                ),
                "code": "organization_status_updated",
                "organization": organization,
            },
            status=status.HTTP_200_OK,
        )

class OrganizationAdminStatusView(APIView):
    """
    Activate or deactivate an administrator's membership
    in a specific organization.
    """

    permission_classes = [IsSuperAdmin]

    def patch(self, request, organization_id, admin_id):

        # 1. Validate request data.
        serializer = OrganizationAdminStatusSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        # 2. Update membership status.
        try:
            membership = update_organization_admin_status(
            organization_id=organization_id,
            admin_id=admin_id,
            is_active=serializer.validated_data["is_active"],
            actor_user_id=request.user.id,
            actor_role=request.user.role,
            )

        except DatabaseError:
            logger.exception(
                "Database error while updating admin membership status."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در تغییر وضعیت عضویت مدیر.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": (
                    "دسترسی مدیر به مجموعه فعال شد."
                    if membership["is_active"]
                    else "دسترسی مدیر به مجموعه غیرفعال شد."
                ),
                "code": "organization_admin_status_updated",
                "membership": membership,
            },
            status=status.HTTP_200_OK,
        )


class OrganizationDistributionView(APIView):
    """
    Return organization distribution statistics.
    Only SUPER_ADMIN can access this endpoint.
    """

    permission_classes = [IsSuperAdmin]

    def get(self, request):

        try:
            result = get_organization_distribution()

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization distribution."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت آمار توزیع مجموعه‌ها.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "آمار توزیع مجموعه‌ها با موفقیت دریافت شد.",
                "code": "organization_distribution_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )

class SuperAdminActivityLogsView(APIView):
    """
    Retrieve recent activities performed by SUPER_ADMIN users.
    Supports pagination.
    """

    permission_classes = [IsSuperAdmin]

    def get(self, request):

        # 1. Validate pagination parameters.
        pagination_serializer = OrganizationPaginationSerializer(
            data=request.query_params
        )

        pagination_serializer.is_valid(
            raise_exception=True
        )

        pagination_data = pagination_serializer.validated_data

        # 2. Retrieve activity logs.
        try:
            result = get_super_admin_activity_logs(
                page=pagination_data["page"],
                page_size=pagination_data["page_size"],
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving super admin activity logs."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت تاریخچه فعالیت‌ها.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Serialize response data.
        response_serializer = SuperAdminActivityLogsResponseSerializer(
            instance=result
        )

        # 4. Return paginated activity logs.
        return Response(
            {
                "success": True,
                "message": "تاریخچه فعالیت‌ها با موفقیت دریافت شد.",
                "code": "activity_logs_retrieved",
                **response_serializer.data,
            },
            status=status.HTTP_200_OK,
        )

class OrganizationDashboardOverviewView(APIView):
    """
    Organization administrator dashboard overview.
    Only the active administrator of the requested organization
    can access its statistics.
    """

    permission_classes = [IsOrganizationAdmin]

    def get(self, request, organization_id):

        try:
            dashboard = get_organization_dashboard_stats(
                organization_id=organization_id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving organization dashboard."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت آمار داشبورد مجموعه.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "آمار داشبورد مجموعه با موفقیت دریافت شد.",
                "code": "organization_dashboard_retrieved",
                "dashboard": dashboard,
            },
            status=status.HTTP_200_OK,
        )