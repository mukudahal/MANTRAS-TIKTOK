# Buffer TikTok setup — held

The Buffer Free channel `@mukundapdahal` is connected. Its timezone is
Asia/Kathmandu, its posting goal is 14 per week, and its posting slots are
06:00 and 19:00 every day is the owner-approved target; actual configuration
must be verified by the live read-only workflow. Keep the queue paused.
The extra `fpl_vortex` connection has no queued posts and is not used here.

`BUFFER_API_KEY` is stored only as a GitHub Actions repository secret. The
**Buffer TikTok read-only preflight** workflow runs on relevant main changes
and on manual dispatch, never on pull requests. `BUFFER_CHANNEL_ID` must be a
repository variable equal to the locked mantra channel ID. The workflow checks
identity, connected/unlocked status, paused queue, timezone and all 14 slots. It cannot create posts or upload media.
The existing dual-platform scheduled workflow and its release flags remain
unchanged and disabled.

Do not unpause the queue, add a scheduled Buffer post, or enable a publishing
workflow before a real video passes the existing audio, visual, scripture,
rights, and duplicate-content gates and the owner approves public release.
Mocked tests are the only posting tests at this stage.

The current Buffer hosting documentation describes direct file uploads to uploads.buffer.com and attachment by asset ID, with assets:write scope and organization ID. This may remove external hosting entirely. The held pure request builders prepare single-request MP4 upload headers (up to 100 MiB) and an automatic customScheduled post at the locked 06:00/19:00 Nepal slots, but do not make network calls. Verify availability on the user's plan, API key scope, organization identity, media acceptance, and actual cost before activating. No external hosting account, paid plan, or public post is authorized by this change. Larger uploads require a resumable tus implementation. Persist intent before any future upload or createPost and reconcile uncertain outcomes; no automatic duplicate retry.

The Free Buffer API includes 1,000 requests per channel per 30 days. A manual
preflight uses one read-only request. No scheduled API requests are configured. The one-time main push check uses the
existing key without exposing it. The API cannot edit the posting schedule;
correct mismatches in the Buffer dashboard.

Sources:
- https://developers.buffer.com/guides/rest-migration.html
- https://developers.buffer.com/types/ScheduleV2.html
- https://support.buffer.com/en-us/articles/using-buffers-api-GtIYIQilz5
- https://developers.buffer.com/examples/create-video-post.html
- https://developers.buffer.com/guides/hosting-media.html
- https://cloudinary.com/documentation/billing_and_plans

Direct upload reference: https://developers.buffer.com/guides/hosting-media.html (current page documents file uploads and asset IDs; older example pages may still show URL-based inputs). Schedule failures now report only sanitized daily slot metadata to help reconcile the confirmed dashboard with API output.


## Queue reconciliation and scheduling guard

A read-only connected Buffer account check on December 8, 2026 found the
FPL TikTok channel but did not find the locked devotional channel in that
organization. A lookup by the previously saved devotional channel ID returned
HTTP 404. This does not establish that the devotional channel is absent from
every other Buffer account. Keep the locked destination; reconnect or authorize
the correct account and rerun the existing read-only preflight. Never substitute
the FPL channel or alter its queue. The inspected organization's reported
scheduled-post limit was 10; do not assume this limit applies to a different
organization or to all channels.

The held pure queue planner takes reconciled live queue usage, actual quota,
occupied slots and the count of approved private videos. It returns only
future unoccupied 06:00/19:00 Kathmandu slots within seven local calendar
days, bounded by available capacity and inventory. Maintain 14 approved
videos privately, not necessarily as 14 scheduled Buffer posts. Re-read
capacity and reconcile pending/uncertain intents before each future submission.
No network mutations, auto-post activation, or approval of media is provided
by this planner. The legacy dual-platform publisher remains disabled.
