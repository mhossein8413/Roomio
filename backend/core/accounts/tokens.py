from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed

def create_jwt_tokens(user):
    """
    Generate Access and Refresh tokens for a user.
    """

    if not user.is_active:
        raise AuthenticationFailed("User is inactive.")

    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }