# Vedic Mantra daily YouTube + TikTok — gated automation

**Status:** Scheduled orchestration and official API clients are present.
**Not live.** No YouTube or TikTok OAuth credentials or approved human chant
library have been provided. Do not turn on live publishing before QA.

## What is scheduled
Two distinct intended posts daily at **07:00** and **20:00** America/New_York.
Both platforms receive the **same selected verse per slot**. Morning and
evening get different verses; the same verse never appears in another slot.
GitHub Actions scheduled runs may start late or be skipped by GitHub.

Repository-wide single-run concurrency + atomic Git commits protect a
shared publication ledger. A mantra or original scene image hash is reserved
once and never chosen again, including after a failed upload or retry.
If a publication is ambiguous, the ledger stops and requires human
reconciliation — do NOT retry just because an API call timed out.

## Production content schema
Every approved item in `data/verified_mantras.json` must additionally have:

- `id, title, source, reference, sanskrit, scripture_evidence`
- `verification_status: "verified"`
- `lines[]`: exact Sanskrit phrases matching the full scripture, in order
- `meaning_lines[]`: complete Nepali meanings, one per phrase
- `chant_file`: OWN or reuse-permitted human Sanskrit chanting recording
- `chant_review_file`: SHA256-bound human pronunciation + rights review,
  with actual per-phrase audio timestamps (see `data/maha_v4_chant_review.json`)
- `scene_images[]`: **different original full-color 9:16 photo/AI images**
  per phrase, 1.3× canvas minimum. No image file reused in a later video.
- `narration_files[]`: permitted, intelligible human Nepali narration files,
  one per explanation phrase. No automated Sanskrit TTS.
- Optional `music_file, music_license_file`.

The pipeline **does not invent fresh Sanskrit verses or use the same image
under different filenames**. SHA256 detects identical images. No zero-cost
service can guarantee unlimited realistic new AI images and verified human
chanting on GitHub's free CPU runners. A replenished approved source library
is required for continuous 730/year production.

## Credentials — put only in GitHub Actions Secrets

GitHub → MANTRAS-TIKTOK → Settings → Secrets and variables → Actions

Set secrets:
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN` (OAuth offline `youtube.upload` scope)
- `TIKTOK_CLIENT_KEY`
- `TIKTOK_CLIENT_SECRET`
- `TIKTOK_REFRESH_TOKEN` from account OAuth
- `TIKTOK_SECRET_ROTATOR_PAT`: **fine-grained, repository-scoped token**
  with only MANTRAS-TIKTOK **Secrets: write** permission, used solely to
  persist TikTok's mandatory rotated refresh tokens encrypted in GitHub.

Set repository **Variables**, only after platform approvals and final
quality review:
- `ENABLE_DUAL_PUBLICATION=true`
- `YOUTUBE_PUBLIC_APPROVED=true`
- `TIKTOK_APP_AUDITED=true` (must reflect actual TikTok audit approval)
- `TIKTOK_CREATOR_CONSENT=true` (creator authorizations and required UI)

Do not share these secret values in chat or commit them.

TikTok Direct Post must be enabled in an approved TikTok app with the
`video.publish` scope. Unaudited clients can post only privately.
TikTok may reject self-only uploader apps in its audit process.
OAuth access tokens expire; refresh tokens ROTATE. The workflow refreshes
tokens and updates GitHub's encrypted secret each scheduled slot.
Official policy may require additional creator UI/consent per post; if
so, unattended posting is not permitted. There is no bypass.

YouTube uses official Google OAuth `youtube.upload` and a resumable MP4 upload.
As of **2026-11-02**, Google lifted forced-private restrictions on
unverified API projects. Owner/channel settings and verification still matter.

## Safety and recovery

1. `Actions → Mantras dual-platform daily 7AM and 8PM Eastern → Run workflow → preflight`.
2. Check `content_blockers`, OAuth credentials and approved media. Do
   not switch on publishing until all are resolved.
3. The app commits an immutable `data/publication_history.json`
   reservation **before** any upload, and records each platform separately.
4. A YouTube or TikTok API failure may mean an upload happened. The state
   becomes `uncertain` and upload is **not retried**. Reconcile the remote
   post manually before changing any ledger entry.
5. TikTok `publish_id` is written to Git **before** transferring MP4 bytes.
6. A single slot cannot be reprocessed automatically, even if the other
   platform was not completed. This prevents duplicate uploads, at the cost of
   requiring operator intervention when one service fails.
7. If unused reviewed mantras or unique images are exhausted, stop and
   show an error rather than repeat an old verse or post bad content.

**Existing FPL VORTEX repositories are not used or modified.**

Official sources:
- https://developers.google.com/youtube/data/guides/uploading_a_video
- https://developers.google.com/youtube/data/revision_history
- https://developers.tiktok.com/docs/en/content-posting-api-get-started
- https://developers.tiktok.com/docs/en/oauth-refresh-a-user-access-token
- https://docs.github.com/en/rest/actions/secrets
