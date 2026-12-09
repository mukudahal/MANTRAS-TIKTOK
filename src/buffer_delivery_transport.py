"""Buffer-only upload and explicit-time post transport.

No CLI, scheduled entry point, or release override. A qualified orchestrator
must persist its reservation and every phase before a mutation and reconcile
uncertain outcomes. Network methods are injectable for offline contract tests.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from urllib import error, request

from .buffer_direct_upload_plan import upload_headers, scheduled_input, UPLOAD_ENDPOINT, API_ENDPOINT, MAX_SINGLE_UPLOAD
from .buffer_preflight import EXPECTED_CHANNEL_ID

ORG = "676b949ec7e5d2b8f8351852"
ID = re.compile(r"[a-f0-9]{24}")
MAX_RESPONSE = 1024 * 1024


class DeliveryUncertain(RuntimeError):
    """Never automatically retry a createPost after an uncertain outcome."""


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _send(req, *, opener=None, timeout=60, status=200):
    opener = opener or request.build_opener(NoRedirect()).open
    try:
        with opener(req, timeout=timeout) as response:
            if response.status != status:
                raise DeliveryUncertain("Unexpected Buffer HTTP status")
            payload = json.loads(response.read(MAX_RESPONSE + 1))
    except (error.URLError, OSError, ValueError, TimeoutError):
        # Do not log raw server errors, request bodies or credentials.
        raise DeliveryUncertain("Buffer response unavailable or invalid; reconcile before retrying") from None
    if not isinstance(payload, dict):
        raise DeliveryUncertain("Malformed Buffer response")
    return payload


def _asset_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise DeliveryUncertain("Buffer did not return a valid asset identifier")
    return value


def upload_video(api_key, content, expected_sha256, *, opener=None):
    """Upload exact already-approved MP4 bytes; never create a social post."""
    if not api_key.strip():
        raise ValueError("Missing Buffer key")
    if not isinstance(content, bytes) or not 0 < len(content) <= MAX_SINGLE_UPLOAD:
        raise ValueError("Video must fit the documented single-request limit")
    if hashlib.sha256(content).hexdigest() != expected_sha256:
        raise ValueError("Approved media digest mismatch")
    headers = upload_headers(ORG, len(content))
    headers["Authorization"] = "Bearer " + api_key
    req = request.Request(UPLOAD_ENDPOINT, data=content, headers=headers, method="POST")
    payload = _send(req, opener=opener, timeout=180, status=201)
    if payload.get("status") != "ready" or payload.get("type") != "video":
        raise DeliveryUncertain("Buffer did not return a ready video asset")
    return _asset_id(payload.get("id"))


def create_scheduled_post(api_key, asset_id, caption, when, now, *, opener=None):
    """One write attempt only; caller must have durable intent already recorded."""
    if not api_key.strip():
        raise ValueError("Missing Buffer key")
    _asset_id(asset_id)
    post_input = scheduled_input(EXPECTED_CHANNEL_ID, asset_id, caption, when, now)
    post_input["metadata"] = {"tiktok": {"isAiGenerated": True}}
    post_input["needsApproval"] = False
    post_input["saveToDraft"] = False
    query = (
        "mutation ScheduleApprovedMantra($input: CreatePostInput!) { "
        "createPost(input: $input) { __typename "
        "... on PostActionSuccess { post { id channelId dueAt status assets { id } } } "
        "... on MutationError { message } } }"
    )
    req = request.Request(
        API_ENDPOINT,
        data=json.dumps({"query": query, "variables": {"input": post_input}}).encode(),
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
        method="POST",
    )
    payload = _send(req, opener=opener, timeout=60)
    data = payload.get("data")
    result = data.get("createPost") if isinstance(data, dict) else None
    if payload.get("errors") or not isinstance(result, dict) or result.get("__typename") != "PostActionSuccess":
        raise DeliveryUncertain("Buffer did not confirm post creation; reconcile before retrying")
    post = result.get("post")
    if not isinstance(post, dict):
        raise DeliveryUncertain("Missing created post")
    try:
        actual = datetime.fromisoformat(post["dueAt"].replace("Z", "+00:00"))
        asset_ids = [a["id"] for a in post["assets"]]
        valid = (actual.tzinfo is not None and actual.astimezone(timezone.utc) == when.astimezone(timezone.utc)
                 and post["channelId"] == EXPECTED_CHANNEL_ID and post["status"] == "scheduled"
                 and asset_ids == [asset_id] and isinstance(post["id"], str) and bool(ID.fullmatch(post["id"])))
    except (KeyError, TypeError, ValueError, AttributeError):
        valid = False
    if not valid:
        raise DeliveryUncertain("Created post did not match the intended channel, asset or exact schedule")
    return {"post_id": post["id"], "asset_id": asset_id, "due_at": post_input["dueAt"], "status": "scheduled"}
