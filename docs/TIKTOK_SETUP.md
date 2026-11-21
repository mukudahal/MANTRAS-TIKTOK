# TikTok integration — not live

TikTok OAuth authorization is separate from GitHub access. Never paste or commit passwords, client secrets, refresh tokens or access tokens.

## Official process
1. Register an application on TikTok for Developers.
2. Apply for Content Posting API / Direct Post capability and `video.publish` scope.
3. Follow TikTok's UX and audit requirements and obtain a creator-granted OAuth access token.
4. At the time the creator reviews/approves each intended publication, query creator info, show identity, allowed privacy options and available interactions, and honor the creator's selection.
5. Do not post a video longer than `max_video_post_duration_sec`; do not truncate the scripture.
6. When the approved workflow calls `/v2/post/publish/video/init/`, immediately durably store the `publish_id` *before* uploading bytes. On network uncertainty, query `/v2/post/publish/status/fetch/` rather than initialize a duplicate post.
7. Consider post **published** only on `PUBLISH_COMPLETE`; merely initiating or uploading is not publication.
8. Always label realistically AI-generated audio/images as appropriate. 

Direct Post client code is present in `src/tiktok_api.py` but NOT wired to daily automation or supplied credentials. Fully unattended public posting is not yet permitted/verified, and an unaudited API client is limited to private viewership.

API documentation:
- https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post
- https://developers.tiktok.com/docs/en/content-posting-api-reference-query-creator-info
- https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status
- https://developers.tiktok.com/docs/en/content-sharing-guidelines

IMPORTANT: TikTok's developer policies include restrictions on applications built only to upload content to an operator's own account. Never use unofficial password bots, scraping, or browser automation to bypass that restriction.
