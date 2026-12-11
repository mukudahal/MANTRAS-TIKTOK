# MANTRAS-TIKTOK — canonical production roadmap

Owner specification: 2026-12-11. Applies exclusively to this repository and TikTok @mukundapdahal via Buffer. This supersedes contradictory older roadmap, schedule and release instructions; older records remain historical evidence. See [STATUS.md](STATUS.md) and [SOURCES.md](SOURCES.md).

## Binding requirements
- **Owner correction 2026-12-11:** Reject the low-detail geometric mesh/eSpeak pilot and all four derived videos. Revert its render, batch, uploader and cron paths; its technical tests do not establish artistic acceptance. Restore yesterday's exact locked Gita 12.9 Steady Edition (PR #40, SHA256 `89d170220bece002ee61649a3e14a0ef49c6fac5bf276991863637797acf0642`) as the visual/audio reference. Keep original Krishna/Arjuna art, Sanskrit/Nepali narration, bansuri/tanpura, ambience and subtitles unchanged. The reference is a steady illustrated cut, not proof of genuine continuous character animation; new animations must meet the locked aesthetic and motion requirements, never fall back to the rejected geometric style. No automatic publication or draft generation from the rejected pipeline.
- Latest owner instruction: initial four videos are verses, not alternating story episodes. Automatic video approval requires 1080×1920 or 4K, 25–60s, H.264/AAC, full decode, no black frames, moving 3D, true peak below −1 dBFS, no clipping or silence over 2s, exact source captions and clean secrets scan. No human review is required for this technical approval. This does not certify pronunciation or remove duplicate-history checks.
- Incremental cost $0/month until the owner supplies a different explicit budget. No paid resource or credential change without approval.
- Morning 07:00 Eastern: unique verified Sanskrit sloka and Nepali meaning, 30–60s, 8–12 shots. Evening 20:00 Eastern: sequential Nepali devotional story, 60–180s, 15–25 shots. America/New_York with DST.
- Production native portrait 2160×3840, 30fps, H.264/AAC 48kHz; actual articulated 3D motion, no still slideshows or artificial eye/flame overlays. 1080×1920 five-second smoke tests are engineering fixtures only.
- First new series: Gayatri #001, Nachiketa episode 1, next unused verse, Nachiketa episode 2. Reconcile older account history, including Gayatri, before initial release; do not silently exempt duplicates.
- Four approved future MP4s where feasible; episode 2 must not be scheduled before confirmed delivery of episode 1.
- First four Buffer uploads are drafts only (a scheduled automatic queue can publish, so it is not a safe hold). Owner granted conditional authorization on 2026-12-11: keep release flags disabled until all four Phase 9 videos and Phase 11 pre-release acceptance are verified; then automatic Buffer scheduling is authorized without further confirmation.
- Phase 11 contains both pre-release acceptance and post-authorization delivery evidence. Actual public delivery and seven-day observation cannot precede authorization. The owner resolved the circular dependency: only pre-release acceptance must pass before automatic publication; post-release checks still remain mandatory for full completion.

## Engineering protocol
One task and one PR at a time, except this prerequisite roadmap PR precedes existing #46. Use agent/phase-<n>-<task> branches for new work. Small changes (aim <400 lines), tests, lint/build/smoke as relevant, PR body describing phase/task/change/test/acceptance. Wait for all checks; repair failures without weakening gates. Squash only green PRs, delete branch when supported, verify main CI and deployment/health. Record verified merged PR and main CI links in STATUS; update checks only after evidence. Never force main or bypass protection. Stop on repeated same CI failure (3), new cost/credential/content approval, ambiguity or unrecoverable deploy failure. No secrets in repository. No other repo writes.

Prioritize pending #46, then audio, 3D, persistent worker, QC, four videos, schedule and final acceptance when phase dependencies conflict. No status box below is certified merely by existing code, mock tests or older CI.

## Phase 1 — GitHub and foundation
- [x] Canonical roadmap/status/source registry merged; existing CI green on main (PR #47, subsequently verified at #46 merge; missing mandatory CI gates remain separately unchecked).
- [ ] PRs #41–45 verified merged with main CI; #46 and remaining production-relevant PRs individually reconciled.
- [ ] Premium V5 architecture and one canonical production entry point; retired paths cannot publish.
- [ ] Every PR and main run lint, unit tests, build, secrets scan, media and scripture checks; required main branch protection verified.
- [ ] Full regression on final main; deploy/health evidence and rollback path.

## Phase 2 — Scripture and editorial
- [ ] Exact Gayatri source text, approved Nepali meaning and 62 eligible scripts bound to pinned approved sources; exclude held doctrine.
- [ ] Exact source equality checked in CI, not self-comparison; approved interpretations and pronunciation evidence.
- [ ] Five-year unique verified verse inventory (calendar coverage including leap days); five-year sequential story plans.
- [ ] Sequential Nachiketa engine and continuity, source-bound scene instructions, Nepali captions/hashtags.
- [ ] Permanent reconciled content history; no repeated scripture, narrative or scene assets.

## Phase 3 — Sanskrit and Nepali audio
- [ ] Approved Sanskrit chant and Nepali voice, language/pronunciation accuracy and canonical transcript alignment.
- [ ] Complete natural sentences, pauses, pacing, consistency; no echo, reverb, duplicate/overlapping speech.
- [ ] Rights-cleared music and audio, balanced mix, measured loudness/true peak, no clipping or silence defects.
- [ ] Real full-length morning/evening synthesis and script-duration tests; demonstrated sustainable no-incremental-cost capacity.

## Phase 4 — Premium 3D
- [ ] Rights-cleared culturally appropriate reusable character models, consistent identities and skeletal/facial rigs.
- [ ] Genuine blinking, expressions, head/hands/body articulation and appropriate mouth sync.
- [ ] Content-specific environments, cinematic lighting/shadows/cameras, narration-aligned unique shots (8–12/15–25).
- [ ] Native 4K render and real character-motion evidence; no static/effect substitutes.
- [ ] Sustainable full daily rendering benchmark and restart recovery.

## Phase 5 — MP4 assembly
- [x] PR #46 assembly code reviewed, merged and existing regression CI green on main.
- [ ] Actual rendered shots and approved audio connected.
- [ ] Measured scene durations, cinematic transitions, exact frame/audio timing.
- [ ] H.264 2160×3840/30fps, AAC 48kHz; correct slot durations, size, checksum and full decode. Owner permits 1080×1920 for practical zero-cost production; held pilot profile does not weaken the existing release gate.
- [x] CI five-second 1080×1920 smoke clip with audio, correct timing, nonblack frames; explicitly not a production video (PR #51, main run 48806798133).
- [ ] Black/frozen-frame and sync checks, corruption rejection; no unnecessary recompression of approved MP4.

## Phase 6 — Quality control
- [ ] Exact Sanskrit/Nepali transcript and pronunciation checks, source/cultural accuracy evidence.
- [ ] Scene relevance, genuine motion, resolution/fps/duration, loudness and licenses checked.
- [ ] Duplicate scripture, story, narration, scene and output detection.
- [ ] Safe technical repair; unresolved critical defects fail closed; trustworthy evidence bound to final MP4.
- [ ] Negative-path CI tests verify that failing quality gates cannot enter release.

## Phase 7 — Durable private worker
- [ ] Authorized private persistent environment; dependencies, Blender, FFmpeg and approved voice runtime; no incremental spend.
- [ ] Secure private audio/video/assets and secrets; publication history reconciled before SQLite bootstrap.
- [ ] Atomic state, locks, backup/restore, restart recovery, no duplicate publishing.
- [ ] Real unattended twice-daily workload benchmark, persistent storage and scheduler integration.

## Phase 8 — Buffer and TikTok
- [ ] Verify exact organization/channel, queue unpaused, API authorization, upload scope and draft mode.
- [ ] Four actual approved MP4 uploads; independently confirmed asset/post IDs, captions, hashtags and AI disclosure (run 48812703934). (rejected; draft deleted; replacement required)
- [ ] Persist upload intent, slot protection and Eastern-time scheduling; reconcile uncertain upload instead of blind retry.
- [ ] First four remain drafts; do not schedule live or enable automatic publication until conditional owner release criteria pass.
- [ ] After authorization only: independent exact automatic schedule and TikTok sent receipt; restart proves no duplicates.

## Phase 9 — Four initial production videos
- [ ] Gayatri #001: full technically approved MP4. (rejected; draft deleted; replacement required)
- [ ] Bhagavad Gita 2.13 #002: full technically approved MP4. (rejected; draft deleted; replacement required)
- [ ] Bhagavad Gita 2.14 #003: full technically approved MP4. (rejected; draft deleted; replacement required)
- [ ] Bhagavad Gita 2.20 #004: full technically approved MP4. (rejected; draft deleted; replacement required)
- [ ] Four distinct approved videos; all owner-defined technical QC gates green on main run 48811879272; four verified Buffer drafts on run 48812703934. No public posting. Phase 9 previously passed technical QC but owner revoked approval. Prior story-series scope superseded for initial batch. (rejected; draft deleted; replacement required)

## Phase 10 — Scheduler
- [ ] 04:00 prepare evening/recover morning; 07:00 morning slot; 13:00 evening readiness deadline.
- [ ] 17:00 prepare tomorrow morning; 20:00 evening slot; 21:00 tomorrow morning readiness deadline.
- [ ] DST, deadline detection, reserve refill, sequencing, rendering/upload connected, recovery without duplicates.
- [ ] Dry-run/held operation proves scheduler and readiness checks without public posts.
- [ ] After explicit release: seven consecutive days of verified actual delivery.

## Phase 11 — Final acceptance (held)
Pre-release:
- [ ] Verified production renderer, approved Sanskrit/Nepali audio, native 4K articulated motion.
- [ ] Four distinct technically approved MP4s in verified Buffer drafts (run 48812703934). (rejected; draft deleted; replacement required)
- [ ] Durable private worker/ledger, actual upload, correct proposed schedule and restart without duplicates.
- [ ] Verified zero-additional-cost capacity, all technical and semantic gates green on main.
- [ ] Verify that the conditional owner release criteria above have all passed.

Post-authorization:
- [ ] Gayatri #001 and evening story actual TikTok receipts; correct automatic scheduling.
- [ ] Seven consecutive successful days, no duplicates, measured $0 incremental spend.
- [ ] Full acceptance report with evidence; only then mark Phase 11 complete.
