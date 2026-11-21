# MANTRAS-TIKTOK implementation plan

## Goal
Two distinct verified Sanskrit-mantra videos daily, intended for 05:00 and 18:00 Asia/Kathmandu. Each shows authentic Sanskrit, licensed human chanting, and clear Nepali explanation with music ducking and fades. Duration follows the full content, subject to TikTok account upload limits.

## Safety gates
- No live schedule or TikTok upload until production quality and posting authorization are verified.
- Do not invent scripture, translations, chant audio, imagery, or licenses.
- Do not publish if an unused verified verse is unavailable.
- Use a transactional durable store for reservation and publishing state; local JSON alone is insufficient for concurrent production.
- Record upload IDs and reconcile uncertain uploads before retries.
- Do not commit TikTok credentials or copyrighted media without permission.
- No paid API or subscription without separate approval.
- TikTok public Direct Post requires appropriate app review, OAuth scopes, creator consent and compliance with platform rules.

## Planned pipeline
1. Curate and verify verse text, source, citation and Nepali explanation.
2. Reserve unique verse in persistent state, including Sanskrit fingerprint.
3. Load licensed Sanskrit chanting and verify completeness.
4. Render natural Nepali narration; test voice service reliability and rights.
5. Prepare properly licensed footage and animate in 9:16 at 1080x1920.
6. Synchronize Sanskrit and Nepali subtitles.
7. Mix narration/chant first; duck instrumental bed and fade music.
8. FFprobe/FFmpeg QA: duration, silence, clipping, black frames, subtitle legibility.
9. Check creator account maximum video duration and API permissions.
10. Publish only with approved authorization; reconcile status and record receipt.

## Deployment stages
Stage 1: registry, tests, sample content review.
Stage 2: audio/video prototype and human quality approval.
Stage 3: persistent ledger, scheduling, failure recovery.
Stage 4: TikTok OAuth and audited publication flow.
Stage 5: enable 05:00/18:00 Nepal-time schedule only after all gates pass.

This repository is isolated from all FPL VORTEX projects.
