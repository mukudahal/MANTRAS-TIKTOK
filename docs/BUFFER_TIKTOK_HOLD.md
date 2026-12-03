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

Buffer's API requires a public, direct, stable HTTPS video URL that stays
reachable until the scheduled post publishes. Buffer does not accept direct
file uploads. Cloudinary currently offers a $0 Free plan with no card and 25
monthly credits, but two daily HD videos may exceed that allowance depending
on duration, storage, transformations, and delivery. Actual file size, video
length, delivery behavior, and monthly cost must be measured before treating
it as a production solution. No hosting account or paid plan is authorized.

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
