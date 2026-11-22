"""Official TikTok Direct Post client. Never called by the automatic schedule.

TikTok requires approved video.publish authorization, creator review/consent,
privacy-option checks, and auditing before public posting. This module does not
circumvent any of those requirements.
"""
import math
import os
import time
from pathlib import Path
from urllib.parse import urlsplit
import requests

BASE = "https://open.tiktokapis.com"
CHUNK_SIZE = 10 * 1024 * 1024
MAX_SINGLE = 64 * 1024 * 1024
MAX_FILE_SIZE = 4 * 1024 * 1024 * 1024


def chunk_plan(video_size: int) -> tuple[int, int]:
    """TikTok official rule: count = floor(size / chunk_size), remainder on LAST chunk."""
    if not 0 < video_size <= MAX_FILE_SIZE:
        raise ValueError("TikTok video size is invalid or exceeds 4 GiB")
    if video_size <= MAX_SINGLE:
        return video_size, 1
    chunk_size = CHUNK_SIZE
    chunks = video_size // chunk_size
    if chunks > 1000 or chunks < 2:
        raise ValueError("Unsupported TikTok upload chunk count")
    return chunk_size, chunks


class TikTokError(RuntimeError):
    pass

class TikTokPublisher:
    def __init__(self, access_token: str, session=None):
        if not access_token:
            raise ValueError("TikTok OAuth access token is required")
        self.token = access_token
        self.session = session or requests.Session()

    def _call(self, path: str, payload=None):
        r = self.session.post(
            BASE + path,
            headers={"Authorization": "Bearer " + self.token,
                     "Content-Type": "application/json; charset=UTF-8"},
            json=payload or {}, timeout=45)
        r.raise_for_status()
        body = r.json()
        if body.get("error", {}).get("code") != "ok":
            raise TikTokError(f"TikTok API error: {body.get('error', {}).get('code')}")
        return body.get("data", {})

    def creator_info(self):
        return self._call("/v2/post/publish/creator_info/query/")

    def status(self, publish_id: str):
        return self._call("/v2/post/publish/status/fetch/", {"publish_id": publish_id})

    def initialize(self, video: Path, caption: str, privacy: str, *, is_aigc=True):
        video = Path(video)
        if not video.is_file():
            raise FileNotFoundError(video)
        size = video.stat().st_size
        if size == 0:
            raise ValueError("Empty MP4")
        if len(caption.encode("utf-16-le")) // 2 > 2200:
            raise ValueError("Caption exceeds TikTok's maximum length")
        creator = self.creator_info()
        if privacy not in creator.get("privacy_level_options", []):
            raise PermissionError("Privacy level not available to the creator")
        if privacy != "SELF_ONLY" and os.getenv("TIKTOK_APP_AUDITED") != "true":
            raise PermissionError("Public posting requires verified TikTok app audit")
        from .video_pipeline import duration
        if duration(video) > creator.get("max_video_post_duration_sec", 0):
            raise ValueError("Complete mantra exceeds creator's supported TikTok duration")
        chunk_size, chunk_count = chunk_plan(size)
        info = {"post_info": {
                    "title": caption, "privacy_level": privacy,
                    "disable_duet": True, "disable_stitch": True,
                    "disable_comment": False,
                    "brand_content_toggle": False,
                    "brand_organic_toggle": False, "is_aigc": bool(is_aigc)},
                "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                                "chunk_size": chunk_size,
                                "total_chunk_count": chunk_count}}
        resp = self._call("/v2/post/publish/video/init/", info)
        if not resp.get("publish_id") or not resp.get("upload_url"):
            raise TikTokError("Upload initialization did not return a publish ID and upload URL")
        return resp

    def upload(self, video: Path, upload_url: str):
        """Upload TikTok chunks exactly once; final chunk absorbs remaining bytes.

        The API requires floor(total bytes / chunk size) as the chunk count.
        A 5MB–64MB file is one chunk. We never re-init an uncertain task.
        """
        p = urlsplit(upload_url)
        host = (p.hostname or "").lower()
        valid_host = (
            host == "open-upload.tiktokapis.com"
            or (host.startswith("upload.") and host.endswith(".tiktokapis.com")
                and host.split(".")[1].isalpha()
                and len(host.split(".")[1]) <= 6)
        )
        if p.scheme != "https" or not valid_host:
            raise ValueError("Unexpected TikTok upload destination")
        video = Path(video)
        size = video.stat().st_size
        chunk_size, count = chunk_plan(size)
        with video.open("rb") as f:
            offset = 0
            for i in range(count):
                length = chunk_size if i < count - 1 else size - offset
                data = f.read(length)
                if len(data) != length:
                    raise TikTokError("Media file changed or truncated during upload")
                end = offset + length - 1
                response = self.session.put(
                    upload_url, data=data,
                    headers={"Content-Type": "video/mp4",
                             "Content-Length": str(length),
                             "Content-Range": f"bytes {offset}-{end}/{size}"},
                    timeout=180)
                response.raise_for_status()
                expected_status = 201 if i == count - 1 else 206
                if response.status_code != expected_status:
                    raise TikTokError(
                        f"TikTok upload status {response.status_code}; expected {expected_status}"
                    )
                offset += length
        if offset != size:
            raise TikTokError("TikTok upload did not transfer every byte")

    def poll(self, publish_id: str, attempts=8, interval=8):
        """Returns unresolved status instead of assuming success or retrying upload."""
        response = None
        for _ in range(attempts):
            response = self.status(publish_id)
            if response.get("status") in ("PUBLISH_COMPLETE", "FAILED", "SEND_TO_USER_INBOX"):
                return response
            time.sleep(interval)
        return response
