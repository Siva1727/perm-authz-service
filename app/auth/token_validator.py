from __future__ import annotations
import time
from typing import Any, Dict, Optional
import requests
import jwt  # PyJWT
from ..config import settings

# Very small in-memory cache for JWKS (issuer -> jwks, exp)
_JWKS_CACHE: dict[str, tuple[dict[str, Any], float]] = {}

_STUB_TOKENS = {
    # token -> user_id (to reproduce the exercise's curl examples)
    "valid_token_for_user123": "user123",
    "valid_token_for_user456": "user456",
    "valid_token_for_user789": "user789",
    "valid_token_for_admin789": "admin789",
}

class TokenValidationError(Exception):
    pass

def _fetch_jwks(issuer: str, jwks_url: Optional[str]) -> dict[str, Any]:
    now = time.time()
    cache_key = jwks_url or issuer
    hit = _JWKS_CACHE.get(cache_key)
    if hit and hit[1] > now:
        return hit[0]

    if jwks_url:
        url = jwks_url
    else:
        # If issuer is discovery endpoint, use as-is; if it's a base issuer, try well-known path
        if issuer.endswith("/.well-known/openid-configuration"):
            cfg = requests.get(issuer, timeout=5).json()
            url = cfg.get("jwks_uri")
        else:
            cfg_url = issuer.rstrip("/") + "/.well-known/openid-configuration"
            cfg = requests.get(cfg_url, timeout=5).json()
            url = cfg.get("jwks_uri")

    jwks = requests.get(url, timeout=5).json()
    # Cache for 5 minutes
    _JWKS_CACHE[cache_key] = (jwks, now + 300)
    return jwks

def _get_signing_key(token_headers: dict[str, Any], jwks: dict[str, Any]) -> dict[str, Any]:
    kid = token_headers.get("kid")
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return key
    raise TokenValidationError("Signing key not found for kid")

def _validate_jwt_jwks(token: str) -> dict[str, Any]:
    if not settings.OIDC_AUDIENCE:
        raise TokenValidationError("OIDC_AUDIENCE not configured")
    if not (settings.OIDC_ISSUER or settings.OIDC_JWKS_URL):
        raise TokenValidationError("OIDC_ISSUER or OIDC_JWKS_URL not configured")

    unverified_headers = jwt.get_unverified_header(token)
    jwks = _fetch_jwks(settings.OIDC_ISSUER or "", settings.OIDC_JWKS_URL)
    key = _get_signing_key(unverified_headers, jwks)

    # Build a public key from JWK
    public_key = jwt.algorithms.RSAAlgorithm.from_jwk(key)

    claims = jwt.decode(
        token,
        key=public_key,
        algorithms=[unverified_headers.get("alg", "RS256")],
        audience=settings.OIDC_AUDIENCE,
        options={"require": ["exp", "iat"]},
    )
    return claims

def _validate_jwt_stub(token: str) -> dict[str, Any]:
    if token not in _STUB_TOKENS:
        raise TokenValidationError("Unknown token in stub mode")
    return {"sub": _STUB_TOKENS[token], "aud": "stub-audience"}

def validate_and_get_user_id(token: str) -> str:
    """Validate a JWT and return the user_id (default from `sub`)."""
    mode = settings.AUTH_PROVIDER.lower()
    if mode == "stub":
        claims = _validate_jwt_stub(token)
    elif mode == "jwks":
        claims = _validate_jwt_jwks(token)
    else:
        raise TokenValidationError(f"Unsupported AUTH_PROVIDER: {settings.AUTH_PROVIDER}")

    user_claim = settings.USER_ID_CLAIM or "sub"
    user_id = claims.get(user_claim)
    if not user_id:
        raise TokenValidationError(f"User id claim '{user_claim}' missing in token")
    return str(user_id)
