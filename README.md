# MANTRAS-TIKTOK 🕉️

An autonomous devotional-video project under development. **Publishing is paused.**
The current delivery requirements, verified progress and next checkpoint are in
[the production roadmap](docs/PUBLISH_READY_ROADMAP.md).

## Locked production target

| Item | Requirement |
| --- | --- |
| Destination | TikTok @mukundapdahal through Buffer |
| Schedule | 07:00 and 20:00 America/New_York |
| Morning | 30–60 seconds: Sanskrit chant, documented speaker/listener/context, Nepali meaning and practical reflection |
| Evening | 60–180 seconds: original scripture-based Nepali story |
| Narrator | Verified owner takes or clone preferred; verified zero-cost language-specific fallback permitted |
| Visuals | Locked cinematic stylized-realistic 3D animation, 2160×3840 at 30 FPS |
| Automation | Automatic quality checks, durable originality history and safe recovery |
| Cost | Zero additional expenditure target; capacity remains to be demonstrated |

## Permanent production format — from post #001

The owner approved [cinematic 3D v2](data/production_style_v2.json) for every future morning mantra and evening story. Post #001 is the held [Gayatri rebuild](data/gayatri_rebuild_plan.json). No subtitles, narration panels, bottom footer or still-image fallback. Old preview workflows and legacy publishing entrypoints are retired; historical code remains for tests and audit only. Do not reset publication history or delete archives. Numbering starts at #001 for the new series; reconcile against actual Buffer/TikTok history before release. No production video is approved yet.

## Current readiness

PRs #18 and #19 are merged. Generic Edge TTS, VITS and premade ElevenLabs
narration entry points are blocked before synthesis. The
[owner-voice workflow](.github/workflows/voice-sample.yml) tests that policy;
it does not generate a listening sample. Retired generic synthesis benchmarks
are not production voice validation.

VoiceStudio's installation-only check passed without private recordings.
Held owner-conditioned CPU/API samples have now been generated. **Neither validated master voice profile nor accepted production narration exists yet.**
[Model qualification](docs/VOICE_MODEL_QUALIFICATION.md) selected a pinned Volt-TTS candidate for private evaluation. [Private infrastructure](docs/PRIVATE_VOICE_INFRASTRUCTURE.md) has passed cloud CPU/API, unattended encrypted-backup recovery, process restart and a fresh-runtime/model-download rebuild. Checkpoint 3 infrastructure qualification is complete; daily production capacity remains unverified. No Mac is required. [Checkpoint 4](docs/OWNER_VOICE_CANDIDATES.md) is active with HELD owner-voice candidates.
Installation, language listings and model-card similarity claims do not prove
correct Sanskrit chanting or a native Nepali cloned voice.

The [Buffer watchdog](.github/workflows/dual-daily-publish.yml) performs read-only
preparation-window, recovery-window and delivery checks. It reports an intentional
release hold separately from API failures and unexpected queue activity. It does
not create media, queue posts, or attempt uploads, and a passing check does not
mean production is ready. Before regular release, the current policy requires four
distinct verified videos (two morning chants and two evening stories). The
[older preview workflow](.github/workflows/daily-mantras.yml) has no automatic
schedule. Buffer upload and publication remain unverified.
The review receipt must include a stable `editorial_key` (`verse_` for the
canonical chant or `story_` for the reviewed plot) and `canonical_text` (the
reviewed core verse or spoken story in Devanagari). The private reserve and ledger
reject reused IDs, content keys, normalized text and MP4 hashes; keep archival
items and reconcile older ledger/history schemas without resetting them.
Publication verification requires the destination TikTok video receipt, not
a Buffer “sent” flag alone.

The repository contains historical image-based preview renderers. They do not
satisfy the approved genuine 3D animation target. See the
[locked visual direction](docs/VISUAL_STYLE_LOCK.md) and
[Blender development notes](docs/PHASE_4_BLENDER.md).

## Verify the foundation without publishing

```bash
python -m pip install -r requirements.txt -r requirements-motion.txt -r requirements-publish.txt
python -m unittest discover -s tests -v
python -m unittest discover -s motion_tests -v
python -m src.dual_poster --mode preflight
```

Media checks require FFmpeg/ffprobe and Devanagari fonts. The shared
[CI environment](.github/actions/test-environment/action.yml) installs them.
Preview flags cannot bypass the narration release checks. Each accepted voice
requires separate evidence of language accuracy and usage rights.

## Privacy and separation

Keep recordings, reference clips, embeddings, model profiles and credentials
private; never commit them or upload them as public Actions artifacts.
Application licenses do not replace model-weight, tokenizer, music or asset
licenses. Keep FPL Vortex, YouTube and Dark Human Psyche work separate.
