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

## December 9 — explicit Nepal-time scheduling

The owner approved retaining America/New_York in Buffer. The read-only connectivity probe now reports the actual queue state and valid channel timezone instead of rejecting an active queue or non-Nepal default slots. All future automated scheduling must use customScheduled with explicit UTC timestamps derived from Asia/Kathmandu 06:00/19:00. Do not rely on Buffer's default slots. This diagnostic does not approve release or enable any uploads; the production hold and media/duplicate checks remain in force. No queue settings are changed by this probe.

## December 9 — superseding owner schedule

The permanent schedule is now 07:00 and 20:00 America/New_York (local Eastern time, DST-aware), replacing the earlier Nepal-time target. Use explicit UTC dueAt timestamps. Historical schedule references above are superseded. The requested one-time catch-up at 19:00 and 20:00 Eastern is not a recurring schedule and must not be submitted without distinct validated media and duplicate checks. The release hold is unchanged.

## December 9 — rolling reserve and delivery watchdog (supersedes earlier schedule text)

Target: four distinct approved Buffer posts in reserve, exactly 07:00 and 20:00 America/New_York. Preparation checks at 04:00 and 17:00, recovery checks at 05:30 and 18:30, delivery checks at 07:20 and 20:20. All runs reconcile the recent due slots and the next four future slots against Buffer. Missing posts, duplicate slots, failed delivery and paused queue are explicit errors, not skipped/successful scheduled jobs. The watchdog performs only read operations and does not claim to generate media, upload or retry mutations. The incomplete production renderer and publisher must be qualified before automatic reserve replenishment can begin. Do not post off-slot or reuse an existing asset as a substitute. A missed slot must remain visible for reconciliation. This uses six scheduled checks/day, normally two API reads/check (about 372 reads in a 31-day month, excluding retries/manual runs); no paid service is introduced.

## Private rolling video reserve

Before first release, stage four distinct validated MP4s, two morning and two evening. The owner-approved target is a rolling four future scheduled posts. Replenish after each confirmed delivery; a reserve shortfall is an alarm, not a reason to cancel an already approved and scheduled post. Never reuse an uncertain or published content ID or video digest. The private vault module saves MP4 and review receipt as a single atomic directory, verifies hashes, dimensions, codecs, duration, and approval evidence, and plans replenishment. Run it only on a durable private filesystem outside the public repository. The scheduled GitHub watchdog reports Buffer reserve deficits; it is not a renderer or a persistent private filesystem. No approved final media or independent persistent production worker has been provisioned, so initial four-video staging is not complete. No production-release flag has been enabled.
