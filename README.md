> Current audio direction: owner cloning is discontinued. Restore male Sanskrit chanting, natural male Nepali narration and the previous devotional music. See [current audio direction](docs/MALE_DEVOTIONAL_AUDIO.md). Older owner-only/clone notes are historical.

# MANTRAS-TIKTOK 🕉️

An autonomous devotional-video project under development. **Publishing is paused.**
The current delivery requirements, verified progress and next checkpoint are in
[the production roadmap](docs/PUBLISH_READY_ROADMAP.md).

## Locked production target

| Item | Requirement |
| --- | --- |
| Destination | TikTok @mukundapdahal through Buffer |
| Schedule | 06:00 and 19:00 Asia/Kathmandu |
| Morning | 30–60 seconds: Sanskrit chant, documented speaker/listener/context, Nepali meaning and practical reflection |
| Evening | 60–180 seconds: original scripture-based Nepali story |
| Narrator | Owner's own voice exclusively, with separate Sanskrit and Nepali profiles |
| Visuals | Locked cinematic stylized-realistic 3D animation, 1080×1920 at 30 FPS |
| Automation | Automatic quality checks, durable originality history and safe recovery |
| Cost | Zero additional expenditure target; capacity remains to be demonstrated |

## Current readiness

PRs #18 and #19 are merged. Generic Edge TTS, VITS and premade ElevenLabs
narration entry points are blocked before synthesis. The
[owner-voice workflow](.github/workflows/voice-sample.yml) tests that policy;
it does not generate a listening sample. Retired generic synthesis benchmarks
are not production voice validation.

VoiceStudio's installation-only check passed without private recordings.
Held owner-conditioned CPU/API samples have now been generated. **Neither validated master voice profile nor accepted production narration exists yet.**
[Model qualification](docs/VOICE_MODEL_QUALIFICATION.md) selected a pinned Volt-TTS candidate for private evaluation. [Private infrastructure](docs/PRIVATE_VOICE_INFRASTRUCTURE.md) has passed cloud CPU/API, unattended encrypted-backup recovery, process restart and a fresh-runtime/model-download rebuild. Checkpoint 3 infrastructure qualification is complete; daily production capacity remains unverified. No Mac is required. [Checkpoint 4](docs/MALE_DEVOTIONAL_AUDIO.md) now restores male chanting/narration and devotional music. Owner-voice candidates are rejected and inactive.
Installation, language listings and model-card similarity claims do not prove
correct Sanskrit chanting or a native Nepali cloned voice.

The legacy [dual-platform scheduler](.github/workflows/dual-daily-publish.yml)
contains the corrected Nepal times and permits only manual nonpublishing
preflight. The [older preview workflow](.github/workflows/daily-mantras.yml)
has no automatic schedule. Legacy YouTube/direct-TikTok code is retained,
but the current destination is TikTok through Buffer. Buffer production
upload, scheduling and publication verification remain outstanding.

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
No preview command or environment flag enables a generic narrator under the
owner-only policy. Future owner-clone generation requires a validated adapter.

## Privacy and separation

Keep recordings, reference clips, embeddings, model profiles and credentials
private; never commit them or upload them as public Actions artifacts.
Application licenses do not replace model-weight, tokenizer, music or asset
licenses. Keep FPL Vortex, YouTube and Dark Human Psyche work separate.
