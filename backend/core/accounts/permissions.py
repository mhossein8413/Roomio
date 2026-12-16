from django.db import connection

from rest_framework.permissions import IsAuthenticated


class PasswordChangeRequiredPermission(IsAuthenticated):
    """
    Enforce password change and student profile completion
    before granting access to protected API endpoints.
    """

    message = "ابتدا باید رمز عبور اولیه خود را تغییر دهید."

    def _has_completed_student_profile(self, user_id):
        """
        Verify that every required student profile field is completed.
        Do not rely only on the is_completed flag.
        """

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.student_profiles sp
                    JOIN public.lifestyle_profiles lp
                        ON lp.student_profile_id = sp.id
                    WHERE sp.user_id = %s

                      AND NULLIF(BTRIM(sp.major), '') IS NOT NULL
                      AND NULLIF(BTRIM(sp.degree), '') IS NOT NULL
                      AND sp.entry_year IS NOT NULL

                      AND NULLIF(BTRIM(lp.sleep_schedule), '') IS NOT NULL
                      AND lp.cleanliness_sensitivity IS NOT NULL
                      AND lp.noise_tolerance IS NOT NULL
                      AND NULLIF(BTRIM(lp.study_habits), '') IS NOT NULL
                      AND lp.social_level IS NOT NULL
                      AND NULLIF(BTRIM(lp.smoking_habit), '') IS NOT NULL

                      AND lp.is_completed = TRUE
                      AND lp.completed_at IS NOT NULL
                )
                """,
                [user_id],
            )

            result = cursor.fetchone()

        return bool(result and result[0])

    def has_permission(self, request, view):

        # 1. Authentication is mandatory.
        if not super().has_permission(request, view):
            return False

        user = request.user

        # 2. First-time password change restriction.
        if getattr(user, "must_change_password", False):

            if getattr(view, "allow_password_change_only", False) is True:
                return True

            self.message = (
                "برای دسترسی به خدمات، ابتدا باید رمز عبور اولیه خود را تغییر دهید."
            )
            return False

        # 3. Student profile completion restriction.
        if getattr(user, "role", None) == "STUDENT":

            # Allow students to retrieve and update their own profile.
            if (
                getattr(view, "allow_incomplete_student_profile", False)
                is True
                and request.method in {"GET", "PUT", "PATCH"}
            ):
                return True

            # Block all other endpoints until the profile is complete.
            if not self._has_completed_student_profile(user.id):

                self.message = (
                    "برای دسترسی به سایر خدمات، ابتدا باید پروفایل خود را تکمیل کنید."
                )
                return False

        # 4. Other users, and students with completed profiles,
        # may proceed to their role-specific permissions.
        return True