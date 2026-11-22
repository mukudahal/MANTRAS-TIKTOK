"""Official Google YouTube Data API uploader; no password automation or fake posting.

2026-11-02 Google removed legacy unverified-project forced-private constraint.
Actual authenticated OAuth scope and account/channel preferences still apply.
"""
from __future__ import annotations

import os
from pathlib import Path

class YouTubeSetupError(RuntimeError):
    pass

def youtube_metadata(title: str, description: str, privacy: str) -> dict:
    if privacy not in {"public", "private", "unlisted"}:
        raise YouTubeSetupError("Select an explicit privacy status")
    if not title.strip() or len(title) > 100:
        raise YouTubeSetupError("YouTube title must be 1–100 characters")
    if not description.strip() or len(description) > 5000:
        raise YouTubeSetupError("YouTube description must be 1–5000 characters")
    return {
        "snippet": {"title": title, "description": description,
                    "categoryId": "22", "defaultLanguage": "ne"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }

class YouTubePublisher:
    def __init__(self, env=None, *, service=None):
        env = env if env is not None else os.environ
        self.env = env
        if service is not None:
            self.api = service
            return
        secrets = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
        if any(not env.get(k) for k in secrets):
            raise YouTubeSetupError("Missing YouTube OAuth refresh token or client credentials")
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        credentials = Credentials(
            token=None, refresh_token=env["YOUTUBE_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=env["YOUTUBE_CLIENT_ID"], client_secret=env["YOUTUBE_CLIENT_SECRET"],
            scopes=["https://www.googleapis.com/auth/youtube.upload"]
        )
        credentials.refresh(Request())
        self.api = build("youtube", "v3", credentials=credentials, cache_discovery=False)

    def upload(self, video: Path, title: str, description: str, privacy="public") -> str:
        from googleapiclient.http import MediaFileUpload
        video = Path(video)
        if not video.is_file() or video.stat().st_size <= 8192:
            raise YouTubeSetupError("No completed MP4 exists for uploading")
        request = self.api.videos().insert(
            part="snippet,status",
            body=youtube_metadata(title, description, privacy),
            media_body=MediaFileUpload(str(video), mimetype="video/mp4",
                                       chunksize=8*1024*1024, resumable=True),
            notifySubscribers=False
        )
        response = None
        while response is None:
            _, response = request.next_chunk(num_retries=0)
        video_id = response.get("id")
        if not video_id:
            raise YouTubeSetupError("YouTube did not acknowledge a video ID")
        return video_id

    def confirm_public(self, video_id: str) -> bool:
        r = self.api.videos().list(part="status,processingDetails", id=video_id).execute()
        videos = r.get("items", [])
        if len(videos) != 1:
            return False
        video = videos[0]
        return (video.get("status", {}).get("privacyStatus") == "public"
                and video.get("processingDetails", {}).get("processingStatus")
                in (None, "succeeded"))
