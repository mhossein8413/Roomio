
import logging

from django.db import DatabaseError

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from tenants.permissions import IsOrganizationAdmin
from dormitories.services import create_block , get_organization_blocks

from .serializers import BlockCreateSerializer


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
