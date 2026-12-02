# MANTRAS-TIKTOK — Phase 0 baseline and upgrade architecture

Audit date: 2026-12-02. Repository: `mukudahal/MANTRAS-TIKTOK` (public). Baseline: `415eae9c8a50ee759eefef23bf863f990a45c8eb` on `main`. Failed commit: `75c61126edaefb95fdd7616e9fd7c81fd645109b`. The Phase 0 change addresses CI and documents the existing production gates.

## Evidence and scope

- GitHub reported `push=true`, the feature branch was created, and a full local clone confirmed the `main` baseline. The Nov 28 commit was checked out in a separate worktree.
- [Failed registry run (Nov 28)](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46186569538/job/141107715089): 47 unittest results, 45 passing, one discovery/import error, one skipped render test. Failure: `tests/test_ingest.py`, line 8, `import numpy as np`; CI installed only `requirements.txt`, but NumPy is in `requirements-motion.txt`. Registry fingerprint assertions themselves passed.
- The historical and current registry workflow use the same Git blob (`ca2413eecfd994c9c834d1ee3a42dbb9b44981b8`). Locally, isolating the historical commit with only `requirements.txt` reproduced `ModuleNotFoundError: No module named 'numpy'` in `test_ingest`. It ran 47 tests in 1.122 s, with 46 passing and one import error. Local FFmpeg was available, so the historical runner's skipped smoke test executed locally. Both updated CI workflows install all three existing Python dependency manifests and explicitly provision FFmpeg and Devanagari fonts. Both run on pull requests with read-only workflow permissions.
- Recent scheduled runs: [Dec 2](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46866360789), [Dec 1](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46639530168), [Nov 30](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46351724596), [Nov 29](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46307396855) skipped. Dec 2 job `143408779062` had no executed steps. All four runs reached the scheduler and skipped the post job before any steps executed.

Local Python 3.11.18 verification with all three dependency manifests installed passed 50 main tests in 2.934 s and nine motion tests in 0.863 s, including the four ingestion cases and the FFmpeg H.264/AAC smoke test. Credential-free preflight measured one verified verse, zero eligible bundles and zero publication reservations.

## Current architecture

```
05:00 / 18:00 Asia/Kathmandu -> dual-daily-publish.yml
    -> job-level ENABLE_DUAL_PUBLICATION flag
    -> src.dual_poster (release settings + slot check)
    -> src.mantra_registry + verified_mantras.json
    -> src.auto_renderer + src.chant_gate (complete asset/review bundle)
    -> TikTok refresh + YouTube initialization
    -> src.dual_automation (durable Git reservation)
    -> src.maha_v4_video + maha_v4_motion (OpenCV/Pillow/FFmpeg)
    -> src.quality (container/codec/size/audio/duration-minimum)
    -> TikTok creator preflight -> YouTube upload/confirm -> TikTok upload/confirm
    -> data/publication_history.json
```

Other paths: `daily-mantras.yml` manual preview; `ingest-library.yml` manual prepare/promote; `src/voice.py` Edge-TTS Sagar neural narration; `src/video_pipeline.py` legacy renderer; `remotion/src/MahaColor.tsx` separate motion sample; sample/voice/quality workflows; `tests/` and `motion_tests/`. No Blender 3D production engine, story generation or serial episode state was found. Do not remove legacy code until tested replacement parity exists.

## Exact gates and evidence

| Stage | Existing condition | Observed state / caveat |
|---|---|---|
| Scheduler job | `github.event_name == 'workflow_dispatch' || vars.ENABLE_DUAL_PUBLICATION == 'true'` | Skipped schedule jobs; condition was false for those runs. Variable value not directly readable; unset vs false vs another value cannot be distinguished. |
| CLI | scheduled mode requires `ENABLE_DUAL_PUBLICATION=true` and explicit valid slot | Falls back to preflight when disabled; schedule cron selects morning/evening. |
| Release settings | `ENABLE_DUAL_PUBLICATION`, `YOUTUBE_PUBLIC_APPROVED`, `TIKTOK_APP_AUDITED`, `TIKTOK_CREATOR_CONSENT` exactly `true` | Not verified in repository settings; documented not approved. Do not enable. |
| OAuth and rotation | all seven secret names below nonempty; then valid remote auth and TikTok refresh persistence | Docs report not authorized; cannot inspect actual values/existence. |
| History | JSON list, unique slot, unused mantra ID and normalized Sanskrit fingerprint, no identical image hashes | History is `[]`. The ledger only covers this automation path. |
| Catalog | required schema, verified status, matching exact phrase text, same counts of phrases/meanings/narration/images | One record in `data/verified_mantras.json`; missing `title`, `lines`, `meaning_lines`, `chant_review_file`, `scene_images`, `narration_files`. Zero eligible bundles. |
| Image gate | at least two distinct images, local relative files >=1024 B, dimensions >=1404x2496, mean saturation >=24 | Assets directories contain placeholders; no production scene library. SHA checks detect only exact bytes. |
| Chant gate | actual audio >=4096 B, approved human recording, same SHA, review name/date/license evidence, correct mantra, exact nonoverlapping cues, unaltered speed, duration checks | Maha review is explicitly unapproved template; no approved production bundle. |
| Narration gate | one local file per meaning; >=4096 B and duration >=0.5s | Missing production files. Docs describe human narration, but ingest generates Edge-TTS without a separately enforced narration rights gate. |
| Rendering and media QA | approved bundle, font, FFmpeg, H.264 1080x1920, audio stream, positive duration, render/QA duration alignment | No full production render proven; no general 180s cap or subtitle/LUFS acceptance in `quality.py`. |
| TikTok preflight | public privacy available and complete duration <= creator max | Runs before YouTube upload; TikTok unavailability blocks YouTube. |
| Upload/ledger | push ledger to main succeeds before remote actions; confirm YouTube public before TikTok; uncertain state stops retry | No live upload is evidenced. The ledger’s direct push must be reconciled with branch rules and PR-only code changes. |

Additional defects to address in the designated phases: `ingest.prepare` skips IDs already in verified catalog, so incomplete Gayatri cannot be enriched through standard ingest; `promote` also rejects an existing ID. `preflight()` tests nonempty env values but does not properly distinguish explicit false approval flags and its `posting_live` summary is weaker than actual release checks. Render/reservation failures permanently consume a verse in current ledger even without a published video; preserve duplicate safety while introducing a controlled reconciliation state. `slot_key()` derives date at execution, so long queue delay can assign the wrong Nepal date. `metadata()` expects `nepali_explanation` but the new `NEEDED` tuple does not include it (registry checks it elsewhere). The chant `ready_for_release()` helper is separate from `approve_recording`; enforce final review in Phase 6. No code changed for these later-phase issues.

### Credentials (existing dual uploader; do not configure prematurely)

Add only through repository Settings > Secrets and variables > Actions > New repository secret. Never paste values into chat or a public file. YouTube: `YOUTUBE_CLIENT_ID` (Google OAuth client with YouTube Data API enabled), `YOUTUBE_CLIENT_SECRET` (same client), `YOUTUBE_REFRESH_TOKEN` (offline access for `https://www.googleapis.com/auth/youtube.upload`; verify whether status checks need additional scope in Phase 7). TikTok: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN` (creator OAuth, `video.publish` for Direct Post); `TIKTOK_SECRET_ROTATOR_PAT` (fine-grained token limited to MANTRAS-TIKTOK with repository Secrets: write). TikTok credentials are not needed for future export-only workflow. Existing repository variables are `ENABLE_DUAL_PUBLICATION`, `YOUTUBE_PUBLIC_APPROVED`, `TIKTOK_APP_AUDITED`, `TIKTOK_CREATOR_CONSENT`. Leave live flags false. Secret presence/validity is not verified. No rotation performed. The initial platform policy check is below. Verify the actual project and upload behavior in Phase 7.

## Proposed target architecture (design, not implemented)

```
Nepal scheduler (05:00 mantra / 18:00 story) -> immutable logical date/slot
 -> curated source catalog + review + provenance -> content planner / episode state
 -> Sanskrit review-bound chant + Nepali script + rights-cleared offline voice
 -> shot plan / character bible -> Blender headless 3D scene and movement
 -> Remotion typography if licensed + FFmpeg composite/mix -> synced captions
 -> 30fps 1080x1920 + slot length & source/rights/quality checks
 -> text/image/frame/audio similarity check + durable slot ledger
 -> private/unlisted YouTube test -> separately approved public publish
 -> TikTok export / notification (direct posting only if officially approved)
 -> reconcile platform receipts + health report + output retention policy
```

Two outputs per day provide 730 scheduled slots per non-leap year. Throughput depends on approved inventory, render capacity and platform availability. Morning 30–60s (do not truncate a chant); evening 60–180s (split at semantic boundaries, hard cap 180s). Default source-backed, original Nepali retellings; maintain character identity while changing unique scene action and composition. Meaningful episode payoff, references and original editorial value are required. Plan deterministic scene versions and content IDs; record asset checksums and versioned build parameters. Chunk renders by shot; only concatenate completed, validated chunks. Measure CPU memory/time on the actual free standard public runner before promising high fidelity or throughput. 180s at 30fps = 5,400 frames. Render budget depends on measured shot complexity. No paid fallback. If model compute, rights, API authorization, or assets are missing, fail closed/export for review rather than substitute lower-quality or unapproved content.

## Prioritized backlog and phase exits

| Phase | Priority | Deliverable and measurable exit |
|---|---|---|
| 0 | P0 | Apply CI dependency fix on feature branch; green registry and dual safety CI including codec test; capture actual totals; audit and architecture reviewed. Verify local suites and both GitHub checks on the PR. |
| 1 | P0 | Schema with source URL/ref, IAST+Devanagari, Nepali, review/license provenance; 60 independently checked unique morning texts; catalog can grow to 365+; repair incomplete entry enrichment without deleting history. Text count is not production-ready asset count. |
| 2 | P0 | Source-backed story/episode planner, Nepali script and shot lists, complete payoff, continuity/faithfulness checks and hard 180s budget. |
| 3 | P0 | Licensed voice shortlist, actual rights review, authentic chant/phonetic review, prosody and SFX mix; two listenable A/B samples; human quality acceptance. Edge-TTS no commercial rights assumption. |
| 4 | P0 | Actual animated 3D geometry, rigs/actions and moving camera, character bible, licensed assets/font, caption sync, chunked render; three 1080x1920 benchmark videos with measured wall time. |
| 5 | P1 | Exact and near-duplicate checks, text/frame/audio signatures, episode progression and per-slot durable reconciliation; unit tests and inventory report. |
| 6 | P0 | Complete per-asset rights manifest, source, duration, loudness, caption, render and SEO validation; optional environment approval and no public release bypass. |
| 7 | P0 | Current API policy/quota verification, independent platform adapters; OAuth private/unlisted test with receipt; TikTok export fallback, explicit public approval. |
| 8 | P1 | Retry/idempotency, timeouts, caching, notifications, daily report, CI/runbook, seven consecutive real or simulated days with logs. |

## License and cost baseline

The CI font package `fonts-noto-core` declares SIL Open Font License 1.1 for the Noto Sans family. Existing `data/media_licenses.json` has three CC0 claims and source pages (Gayatri chant, Himalayan sunrise, flute). Files and independent rights evidence have not been reviewed in this phase. Existing samples do not establish rights to all media or approved pronunciation. The Gayatri sample metadata allows AI reading fallback; never use this as verified chant. FFprobe measured two H.264/AAC samples (44.480 s and 56.333 s, both 1080×1920 at 30 fps) and an 18.648 s Sagar sample. Spoken quality and pronunciation were not independently judged. Remotion version 4.0.534 requires license eligibility review; do not assume MIT or universal free commercial use. Existing Sagar uses unofficial online Edge-TTS; package license does not confer voice/service usage rights. Record font and renderer distribution terms, actual model-weight licenses, dataset/asset provenance, music licenses and attribution before production. No new assets/models are added by this patch. CI uses existing dependency manifests and ordinary public runner packages only. No additional spending authorized, no paid APIs. Public GitHub standard runner compute target $0; storage/artifact quota and compute capacity are separate constraints. Historical README mentions exhausted artifact quota and Wikimedia rate limits; not independently remeasured.

## Platform policy baseline

- [YouTube’s current quota guide](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits) lists 100 `videos.insert` calls per day by default and says unverified projects can upload public or unlisted videos within their default quota. The [current endpoint reference](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert) agrees. The [July 2020 revision history](https://developers.google.com/youtube/data/revision_history#july-28-2020) describes the earlier private-only policy. The actual project's quota, OAuth status and resulting upload privacy remain unverified. Start with an explicit private test in Phase 7.
- [TikTok's current Direct Post guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines) exclude utilities for accounts the developer or team manages. Plan upload-ready manual exports and keep YouTube independent of TikTok.

## Phase checklist

| Phase | Status |
|---|---|
| 0 · Audit and baseline | [x] Historical failure reproduced, publishing gates traced, local CI baseline verified. See [PR #1 checks](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/1/checks) for hosted verification and merge status. |
| 1 · Content database and scripture pipeline | See [Phase 1 catalog and verification](SCRIPTURE_CATALOG.md). |
| 2 · Original story engine | [ ] Pending |
| 3 · Natural voice | [ ] Pending |
| 4 · Real animation and graphics | [ ] Pending |
| 5 · Anti-repetition | [ ] Pending |
| 6 · Compliance and quality gates | [ ] Pending |
| 7 · Publishing | [ ] Pending |
| 8 · Reliability, monitoring and docs | [ ] Pending |
