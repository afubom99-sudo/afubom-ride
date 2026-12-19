from typing import Any

from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests
from google.oauth2 import id_token

from backend.app.core.config import get_settings


GOOGLE_ISSUER = "https://accounts.google.com"


class GoogleIdentityNotConfigured(RuntimeError):
    pass


def verify_google_credential(credential: str) -> dict[str, Any]:
    client_id = get_settings().google_oauth_client_id
    if not client_id:
        raise GoogleIdentityNotConfigured("Google sign-in is not configured")

    try:
        claims = id_token.verify_oauth2_token(
            credential,
            requests.Request(),
            audience=client_id,
        )
    except (GoogleAuthError, ValueError) as exc:
        raise ValueError("Invalid Google credential") from exc

    if claims.get("iss") not in {"accounts.google.com", GOOGLE_ISSUER}:
        raise ValueError("Invalid Google issuer")
    if claims.get("email_verified") is not True:
        raise ValueError("Google email is not verified")
    if not claims.get("sub") or not claims.get("email"):
        raise ValueError("Google identity is incomplete")
    return claims