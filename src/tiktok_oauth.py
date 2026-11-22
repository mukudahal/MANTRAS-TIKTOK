"""TikTok access token rotation into an encrypted GitHub Actions secret.

All APIs are official. No passwords, access tokens, or plaintext refresh tokens
are committed to the repository or written to logs.
"""
from __future__ import annotations
import base64
import os
import requests

TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
GITHUB_API = "https://api.github.com"
REPO = "mukudahal/MANTRAS-TIKTOK"

class TikTokAuthError(RuntimeError):
    pass


def _required(e: dict) -> None:
    keys = ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN",
            "TIKTOK_SECRET_ROTATOR_PAT")
    if any(not e.get(key) for key in keys):
        raise TikTokAuthError(
            "TikTok OAuth client, refresh token or GitHub Secrets-write credential is missing"
        )


def save_rotated_refresh_token(refresh_token: str, pat: str, session=None) -> None:
    from nacl import encoding, public
    client = session or requests.Session()
    headers = {"Authorization": f"Bearer {pat}",
               "Accept": "application/vnd.github+json"}
    key_response = client.get(
        f"{GITHUB_API}/repos/{REPO}/actions/secrets/public-key",
        headers=headers, timeout=30)
    key_response.raise_for_status()
    key = key_response.json()
    if not key.get("key") or not key.get("key_id"):
        raise TikTokAuthError("GitHub did not return the encryption public key")
    box = public.SealedBox(public.PublicKey(key["key"].encode("utf-8"),
                                           encoder=encoding.Base64Encoder))
    encrypted = base64.b64encode(box.encrypt(refresh_token.encode("utf-8"))).decode("ascii")
    result = client.put(
        f"{GITHUB_API}/repos/{REPO}/actions/secrets/TIKTOK_REFRESH_TOKEN",
        headers=headers,
        json={"encrypted_value": encrypted, "key_id": key["key_id"]}, timeout=30)
    result.raise_for_status()
    if result.status_code not in (201, 204):
        raise TikTokAuthError("GitHub refused to store rotated TikTok refresh token")


def refresh_tiktok_access(env=None, session=None, writer=None) -> str:
    """Always rotate token before upload; fail if secure storage is not available."""
    e = env if env is not None else os.environ
    _required(e)
    if e.get("GITHUB_REPOSITORY") != REPO:
        raise TikTokAuthError("Refuse TikTok secret rotation outside authorized repository")
    client = session or requests.Session()
    response = client.post(
        TOKEN_URL, data={
            "client_key": e["TIKTOK_CLIENT_KEY"],
            "client_secret": e["TIKTOK_CLIENT_SECRET"],
            "grant_type": "refresh_token",
            "refresh_token": e["TIKTOK_REFRESH_TOKEN"],
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=40
    )
    response.raise_for_status()
    body = response.json()
    data = body.get("data", body)
    access = data.get("access_token")
    rotated = data.get("refresh_token")
    if not access or not rotated:
        raise TikTokAuthError("TikTok failed to issue new OAuth access and refresh tokens")
    # This write is required to complete before any public-upload attempt.
    (writer or save_rotated_refresh_token)(
        rotated, e["TIKTOK_SECRET_ROTATOR_PAT"], session=client
    )
    return access
