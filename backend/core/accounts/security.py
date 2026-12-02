import hashlib
import hmac
import unicodedata

from django.conf import settings


def normalize_national_id(national_id: str) -> str:
    """
    Normalize national ID digits to English digits.
    Keep the value as string to preserve leading zeros.
    """

    if not isinstance(national_id, str):
        raise ValueError("National ID must be a string.")

    national_id = national_id.strip()

    normalized = []

    for char in national_id:
        try:
            normalized.append(str(unicodedata.decimal(char)))
        except ValueError:
            raise ValueError("National ID contains invalid characters.")

    result = "".join(normalized)

    if len(result) != 10:
        raise ValueError("National ID must contain exactly 10 digits.")

    return result


def hash_national_id(national_id: str) -> str:
    """
    Generate HMAC-SHA256 hash for a national ID.
    """

    normalized_id = normalize_national_id(national_id)

    secret_key = settings.NATIONAL_ID_HMAC_KEY

    if not secret_key or len(secret_key) < 32:
        raise RuntimeError(
            "NATIONAL_ID_HMAC_KEY is missing or too short."
        )

    return hmac.new(
        secret_key.encode("utf-8"),
        normalized_id.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_national_id(
    national_id: str,
    stored_hash: str,
) -> bool:
    """
    Compare submitted national ID with its stored HMAC hash.
    """

    try:
        calculated_hash = hash_national_id(national_id)
    except ValueError:
        return False

    return hmac.compare_digest(
        calculated_hash,
        stored_hash.strip(),
    )