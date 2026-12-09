# MANTRAS-TIKTOK production roadmap

Owner requirements consolidated December 3, 2026. This is a delivery checklist,
not evidence that the capabilities below exist. Historical installation and
benchmark successes do not establish production readiness. Keep FPL Vortex,
YouTube and Dark Human Psyche separate. No additional spending authorized.

## Locked output

| Requirement | Target |
| --- | --- |
| Publishing | TikTok @mukundapdahal through Buffer |
| Schedule | 07:00 and 20:00 America/New_York, 14/week, 730/non-leap year |
| Morning | 30–60 seconds; Sanskrit chant → sourced speaker/listener/context → यसको अर्थ / अर्थात् → natural Nepali meaning → practical reflection |
| Evening | 60–180 seconds; original, scripture-based Nepali story |
| Voice | Owner only; MANTRAS_SANSKRIT_MASTER and MANTRAS_NEPALI_MASTER are logical names, not created profiles |
| Visuals | Locked premium cinematic stylized-realistic 3D, genuine character movement; no slideshow replacement |
| Media | 1080×1920, 30 FPS; licensed music/SFX, no narration subtitles or footer; separately approved Devanagari scripture typography only |
| Automation | Automatic validation, no routine manual listening requirement; hold when evidence is insufficient |
| Originality | No repeated shlokas, stories or substantially identical videos; reusable characters and owner voice permitted |
| Cost | $0 additional target; sustainable capacity must be measured, not assumed |

## Owner-approved permanent replacement — December 8

All new posts beginning with #001 follow `data/production_style_v2.json`; no still-image slide shows, subtitles, footer or narration panels. Reuse only locked approved character assets and validated owner voice. Morning and evening timing is unchanged. Retired render/publish entrypoints fail closed; old media and source archives remain audit evidence only. The initial Gayatri plan is held; no completed video or Buffer delivery has been demonstrated.

## Current verified status — December 3, 2026

- PR #18 merged as 9dd1b95790c1f2b1a8fe48d8336122fc774d7c77: owner-only narration safeguards, corrected legacy schedule and consolidated roadmap.
- PR #19 merged as 1287f5d391cc79f289d8371b6ee9a9f4bd5f9060: VoiceStudio installation-only evaluation and owner-voice requirement.
- PR #18 head 93b357d passed [registry tests](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/47177580195), [publishing safety](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/47177580158), [owner voice policy](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/47177580159) and historical script tests. Generic synthesis benchmark workflows are explicitly retired, not passed synthesis tests.
- PR #19 head bb2ea8f passed [installation](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/47174244274), registry and safety checks. No voice recordings were supplied to its public runner.
- Local integration of both PRs: 103 repository tests and 10 motion/audio tests passed. No-upload preflight, screenplay compilation, dependency check and shell syntax were verified during this checkpoint.
- The old automatic ElevenLabs account diagnostic returned HTTP 401 in [run 47177836387](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/47177836387). Credentials were not repaired or exposed. This unused diagnostic is now manual-only; it does not validate or enable an owner clone and is not a production dependency.
- Original Sanskrit and Nepali recordings are now privately staged. Actual pinned weights passed byte-level checks, and held owner-conditioned CPU/API trials completed. Exact transcripts and validated production master profiles remain outstanding. Private cloud recovery is verified; sustainable production deployment and final-quality rendering have not been demonstrated.
- Checkpoint 3 trial evidence: [private infrastructure status](PRIVATE_VOICE_INFRASTRUCTURE.md). The encrypted reference/profile backup and separate recovery key were saved privately; neither is committed here.
- Owner requested publishing resumption on December 3. Authorization is recorded for this project’s TikTok account via Buffer. No additional publishing approval is needed once the agreed release requirements pass; current blockers are technical and quality prerequisites. No post was made.
- Publishing remains paused. Repository reconciliation is complete; the broader infrastructure workstream and production readiness are not complete.

## Active checkpoint

**Checkpoint 1 — repository reconciliation:** complete in scope above. Both older PRs are merged, historical schedule was 06:00/19:00 Kathmandu (superseded by 07:00/20:00 US Eastern on December 9), generic fallback generation is blocked, and obsolete automatic benchmarks are retired. The historical cancelled runs are superseded by passing checks on the corrected head.

**Checkpoint 2 — cloning model qualification:** complete for static selection. Volt-TTS revision `57319e57c7dd9643e82e8021668c8e1aaec1187c` is selected for a private trial after separate published weight/application license review, actual Sanskrit/Nepali config checks and source/interface inspection. See [qualification evidence](VOICE_MODEL_QUALIFICATION.md), [notices](VOICE_MODEL_NOTICES.md) and [artifact/check record](../data/voice_model_qualification.json). This is not a validated production clone.

**Checkpoint 3 — private cloud infrastructure qualification: COMPLETE.** Actual model hashes, offline CPU/API trials, authenticated access, private permissions and durable encrypted backups passed. An unattended cloud run restored all five private files, checked permissions/content and rejected tampering. A cold-rebuild rehearsal used a fresh virtual environment, fresh public-model download and saved private inputs; both language smoke calls passed. No Mac or additional paid service was used. This qualifies private evaluation infrastructure; a newly provisioned-environment test and sustainable daily account capacity remain production rollout/reliability gates. See [evidence and limits](PRIVATE_VOICE_INFRASTRUCTURE.md).

**Active checkpoint 4 — owner voice profiles and MP3s: IN PROGRESS.** Pause-bounded owner clips and private, inactive master-profile candidates are prepared. Exact reference transcripts and automatic pronunciation/identity acceptance remain unverified. Candidate MP3 generation is HELD and cannot enable publishing. See [checkpoint 4](OWNER_VOICE_CANDIDATES.md).

## Ordered delivery checkpoints

1. [x] Reconcile PR #18/#19, cancelled checks, retired generic workflows and current schedule/status docs; merge only verified changes.
2. [x] Identify a zero-license-fee commercial-compatible cloning candidate for private evaluation, with static evidence for both languages and separate published application/weight license review; runtime and voice acceptance remain checkpoints 3–5.
3. [x] Qualify restartable private cloud inference, authenticated access, private reference storage/backups, pinned configuration and cold-rebuild recovery; prevent public artifacts and credential/model exposure. Sustained production capacity remains a rollout gate.
4. [ ] Clean original clips, pair exact transcripts, create both master profiles; synthesize NEW Sanskrit and Nepali text plus evening narration. Deliver actual MP3s and preserve comparison evidence.
5. [ ] Calibrate automatic voice/pronunciation validation against real human recordings; lock validated configuration, pronunciation dictionary and recovery. No generic fallback.
6. [ ] Complete licensed music/SFX and audio mastering, ducking, denoising, EQ/compression, clipping prevention, approximately −14 LUFS and −1.5 dBTP ceiling, verified duration and narration-to-shot timing; no subtitles.
7. [ ] Complete reusable original characters/environments and genuine animation matching the locked visual direction.
8. [ ] Benchmark and optimize rendering at final quality within measured free capacity; preserve quality and resumable chunks.
9. [ ] Expand to 365 verified morning shlokas and 365 unique evening plans, then continuously expand; complete story/screenplay engine.
10. [ ] Implement durable content state, semantic/media duplicate prevention and safe reservation recovery.
11. [ ] Complete calibrated automatic quality gates, independent hard rejections and bounded regeneration.
12. [ ] Produce complete morning and evening pilot videos satisfying all gates.
13. [ ] Complete TikTok-only Buffer upload, schedule, receipts, verification, reconciliation and safe retry; first end-to-end publication only after gates pass.
14. [ ] Maintain seven-day/14-approved-video inventory; demonstrate seven consecutive days of reliable sustainable production and recovery.
15. [ ] Activate twice-daily publishing, then validate analytics-driven improvement with comparable-age measurements.

## Complete workstreams retained from owner's outstanding-work inventory

### Phase 0 — Infrastructure

- [ ] Repair incomplete mantra enrichment and strict publication-flag validation.
- [ ] Handle delayed workflows using the intended US Eastern publication date/time.
- [ ] Release provably unused failed reservations safely; retain uncertain uploads for reconciliation.
- [ ] Durable production state, dependency compatibility, private voice storage/backups and credential protection.
- [ ] Monitor computing, storage and API limits; reconcile all live schedule references and Buffer's evening mismatch.

### Phase 1 — Scripture

- [ ] Expand Gita, Ramayana, Mahabharata, Shiva/Vishnu/other suitable Puranas, Upanishads and appropriate Vedic sources.
- [ ] Verify Sanskrit spelling/grammar, IAST, chapter/verse/source, documented speaker/listener/context and doctrinal accuracy.
- [ ] Accurate Nepali/English meanings; distinguish original motivational interpretation from scripture.
- [ ] Automatic authoritative-source validation; reject fabricated/unsupported quotations; safeguards for Vedic recitation.
- [ ] Baseline inventory reported as 69 verified/61 media-eligible/8 held; re-audit before claiming counts or finished videos.

### Phase 2 — Story and screenplay

- [ ] Original natural conversational Nepali, hooks, character introductions, emotional arcs, dialogue, continuity, conflict/resolution and meaningful endings.
- [ ] Scene descriptions, camera/animation directions, unique episodes and permanent episode history.
- [ ] Scriptural/factual validation, narration-duration estimates and enforced morning/evening limits.
- [ ] Titles, descriptions, hashtags and no burned-in subtitles; separately approved Devanagari verse typography only; avoid robotic/repetitive/formal writing.

### Phase 3 — Voice and audio mathematics

- [ ] FFT/STFT, mel spectrograms/MFCC, speaker embeddings/cosine similarity, DTW, pitch/formants, phoneme alignment, calibrated statistical confidence and prosody.
- [ ] Sanskrit vowel lengths, consonants/compounds, sandhi, pauses, traditional rhythm, required accents and full-verse text coverage; reliable calibrated Sanskrit recognition.
- [ ] Native Nepali accent, speed, motivation/emotion, natural pauses, religious-name pronunciation and reliable calibrated Nepali recognition.
- [ ] Compare genuine human baselines before setting thresholds; previous ASR errors make uncalibrated CER an unsafe acceptance gate. Similarity alone never certifies pronunciation.

### Phase 4 — 3D assets, animation and mathematics

- [ ] Original Shiva, Krishna, Arjuna, Rama, Hanuman, sages, kings/supporting characters; permanent references, facial structures, proportions, costumes, ornaments and sacred attributes.
- [ ] Kailash, Kurukshetra, temples/palaces, forests/ashrams, rivers/mountains/celestial environments; textures/materials and rights-cleared asset library.
- [ ] Skeleton/facial/eye animation, blinking, walk/run, hands/fingers, interaction, lip-sync/emotion, cloth/hair, foliage/wind, water/fire/smoke/particles, suitable mocap and smooth transitions.
- [ ] Cinematic cameras, shadows/lighting, atmosphere and grading; verify temporal consistency and computational geometry.
- [ ] Configure Blender's transforms/matrices, quaternions/SLERP, FK/IK, Bézier/spline paths, physics differential equations, numerical pose optimization, collisions, procedural noise, perspective, radiance and Monte Carlo rendering; benchmark rather than rebuild these engines.
- [ ] Eevee/Cycles, adaptive samples/denoise, LOD, frustum/occlusion culling, mesh/texture/shader optimization, instancing, baking/caches, shot parallelism, CPU/memory tuning, free GPU evaluation, checkpoints, adaptive complexity, preview/final presets and FFmpeg encoding.
- [ ] Reproduce throughput: reported 27.72 s/frame × 7,200 daily frames ≈55.44 serial hours at maximum durations. Historical rig/frame/vertex numbers require benchmark evidence before repeating as current facts.

### Phase 5 — Originality and durable history

- [ ] Scripture/story IDs; normalized Sanskrit hashes and Nepali fingerprints; semantic embeddings/cosine/near-duplicate story checks.
- [ ] Audio fingerprints, perceptual image hashes, video-frame and scene similarity; repeated hooks/lessons.
- [ ] Episode continuity, topic/character diversity and automatic duplicate replacement; preserve permanent history.

### Phase 6 — Quality

- [ ] Scripture/sources, natural grammar, originality, cultural accuracy, hook/conclusion, captions and rights/licenses.
- [ ] Owner identity/pronunciation/naturalness, AV/lip-sync, character consistency, broken geometry/abnormal motion/flicker/black frames, caption overlap, clipping, dimensions/FPS and duration.
- [ ] Calibrate provisional scoring: scripture/facts 25%, voice/pronunciation 25%, animation 20%, storytelling 15%, originality 10%, technical 5%.
- [ ] Measure false accepts/rejects, anomalies, multi-objective tradeoffs and bounded regeneration. Wrong scripture, unrelated voice and missing rights reject independently of aggregate score. Proposed weights are not validated implementation.

### Phase 7 — TikTok through Buffer

- [ ] Verify @mukundapdahal identity/connection/authorization/API permissions, 07:00 and 20:00 US Eastern slots, upload/file-size limits and secure direct asset upload.
- [ ] Custom scheduling, titles/captions/hashtags, scheduled-post verification, actual TikTok publication verification and stuck/failed upload detection.
- [ ] Duplicate-post prevention, durable receipts and safe retry/reconciliation; no uncertain-upload blind retry.
- [ ] Replace separate legacy YouTube/direct-TikTok production coupling with TikTok-only Buffer integration; keep unrelated projects separate.

### Phase 8 — Analytics and reliability

- [ ] Views/likes/comments/shares, saves/watch time/completion/retention where accessible, follower growth and equivalent-age comparisons.
- [ ] Evaluate topics/story patterns, pace/duration, hooks and soundtracks using descriptive stats, moving/exponential averages, regression, Bayesian inference, time series, A/B tests and bandits.
- [ ] Validate multi-objective quality/engagement/cost optimization, failure prediction and resource allocation.
- [ ] Automatic inventory replenishment, quota/capacity monitoring, checkpoints/recovery, retained audio/render chunks, computation reuse and corruption detection.
- [ ] Secure backups, permanent history, versioned voices and license records, daily health/failure reports and sustainable seven-day reliability evidence.

## Completion rule

Every checkpoint needs runnable evidence, results and remaining limitations.
Code merged, models installed and held previews generated are separate states.
Never mark the whole project ready until end-to-end production, publication
receipts and sustainable inventory/recovery have been verified.
