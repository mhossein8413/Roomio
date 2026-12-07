from accounts.permissions import PasswordChangeRequiredPermission
from django.db import connection

class IsSuperAdmin(PasswordChangeRequiredPermission):
    """
    Allow access only to SUPER_ADMIN users.
    Also enforce the mandatory password-change restriction.
    """

    message = "فقط مدیر کل به این بخش دسترسی دارد."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        return getattr(request.user, "role", None) == "SUPER_ADMIN"

class IsOrganizationAdmin(PasswordChangeRequiredPermission):
    message = "فقط مدیر فعال این مجموعه به این بخش دسترسی دارد."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if getattr(request.user, "role", None) != "ORGANIZATION_ADMIN":
            return False

        organization_id = view.kwargs.get("organization_id")

        if organization_id is None:
            return False

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.organizations o
                    JOIN public.organization_memberships om
                        ON om.organization_id = o.id
                    WHERE o.id = %s
                      AND o.is_active = TRUE
                      AND om.user_id = %s
                      AND om.is_active = TRUE
                      AND om.membership_role = 'ADMIN'
                )
                """,
                [organization_id, request.user.id],
            )

            return cursor.fetchone()[0]