# MANTRAS-TIKTOK 🕉️

Current delivery requirements and remaining work: [publish-ready roadmap](docs/PUBLISH_READY_ROADMAP.md). Owner-only voice generation is held until a validated private clone adapter exists. Historical generic-voice benchmarks are not production approval.

> **November 2026 status — dual-platform scheduler installed, publishing NOT LIVE.**
> GitHub Actions now defines **06:00 and 19:00 Asia/Kathmandu**, with a shared
> no-repeat mantra/image ledger, reviewed real-human chanting requirement,
> official YouTube and TikTok upload clients, and fail-closed retries.
> **No TikTok or YouTube account has been authorized in this repository** and
> there are **zero fully prepared verse/scene/chant bundles**; therefore the
> scheduled workflow deliberately does not post yet. Never enable public
> publishing before connecting OAuth, verifying the asset bank and reviewing
> one complete original-color MP4.

**New automation:** [daily dual-posting workflow](.github/workflows/dual-daily-publish.yml),
[detailed credential/content setup](docs/DUAL_POSTING_SETUP.md),
[no-network daily safety tests](.github/workflows/dual-preflight-ci.yml).

The legacy `daily-mantras.yml` is now **manual preview only**, avoiding two
independent cron runners competing for the same mantra.


A safety-first, zero-subscription prototype for two daily **unique Sanskrit mantra + Nepali explanation** vertical videos.

**Repository state:** Production render pipeline, licensed-media download, duplicate-protection ledger, and timezone-aware GitHub Actions schedule are implemented. **TikTok autoposting is NOT activated.** Do not represent previews as published posts.

## Designed schedule
- 06:00 Nepal time: morning mantra
- 19:00 Nepal time: evening mantra

Workflow: [daily-mantras.yml](.github/workflows/daily-mantras.yml), currently gated by repository variable `ENABLE_AUTOMATION=false`.

## What it does
1. Selects a verified unused mantra without repeating scripture text.
2. Downloads only allowlisted and properly documented licensed source recordings and a real photograph.
3. Uses `ne-NP-SagarNeural` for the Nepali explanation (testing and usage rights must be approved).
4. Places complete Sanskrit chanting before the Nepali explanation, without trimming the source verse.
5. Renders vertical 1080×1920 H.264 with cinematic slow image motion and readable Devanagari slides.
6. If approved music is supplied, automatically ducks it beneath the narrator and fades the instrumental bed.
7. Fails closed if the manuscript, media license, voice rights, durable ledger, or final video QA is unavailable.
8. Persists reservations in Git before scheduled production to prevent repeated mantras.

## Current content
One pilot verse: **Rigveda 3.62.10 (Gāyatrī)**, checked against [Sanskrit Wikisource](https://sa.wikisource.org/wiki/ऋग्वेदः_सूक्तं_३.६२). The accompanying Commons recording and photo are both CC0, with license evidence in `data/media_licenses.json`. Audio must still receive human pronunciation/synchronization review before posting.

## Test on GitHub
Go to **Actions → MANTRAS - Nepal Morning and Evening → Run workflow → preflight**. This checks the foundation without generating a TikTok post. The first full preview requires voice permissions approval.

## Local preview (never posts)
```bash
python -m pip install -r requirements.txt
sudo apt-get install ffmpeg fonts-noto-core
python -m src.main --mode preflight
# Once you have confirmed acceptable voice rights, set EDGE_VOICE_USE_APPROVED=true
python -m src.main --mode preview --mantra-id rigveda_3_62_10
```

## Security, platforms, and licensing
- Never put TikTok tokens, passwords or licensed recordings without permission into this repository.
- Edge-TTS accesses an unofficial, network-dependent service; $0 access is not a commercial-use guarantee.
- TikTok public Direct Post requires approved API integration, TikTok creator OAuth and user consent; unaudited clients are limited to private posts.
- The repository contains no live TikTok upload keys and never publishes without explicit authorization.
- Two videos daily require an ongoing verified, licensed mantra/audio library. One pilot is not enough to sustain the schedule.
- All unrelated FPL VORTEX repositories remain untouched.

See [Implementation plan](docs/IMPLEMENTATION_PLAN.md) and [Assets policy](docs/ASSETS.md).

## Sagar voice listening sample
A separate [nonpublishing voice sample workflow](.github/workflows/voice-sample.yml) generates a short Nepali MP3 and stores it in `samples/sagar_nepali_sample.mp3`. The GitHub Actions artifact quota on the account is currently exhausted, so the short test sample is stored as a regular tracked file instead. Do not commit large rendered MP4s to Git.

## Wikimedia 429 / offline licensed media
The first real pilot could not fetch CC0 source audio because Wikimedia returned **429 Too Many Requests** to GitHub's shared runner. This is an external rate limit, not a licence error. The renderer now prefers local files from this private repository and produces a clear error if remote downloading is unavailable.

For a reliable full pilot, place these verified CC0 files in the three matching folders:
1. `assets/chanting/gayatri_mantra.ogg` — [Gayatri mantra recording](https://commons.wikimedia.org/wiki/File:Gayatri_mantra.ogg)
2. `assets/backgrounds/himalaya_sunrise.jpg` — [Real Himalayan sunrise photo](https://commons.wikimedia.org/wiki/File:Himalaya_sunrise.jpg)
3. `assets/music/auspicious_flutes.ogg` — [Flute underscore](https://commons.wikimedia.org/wiki/File:John_Bartmann_-_auspicious-flutes-master.ogg)

These assets retain creator/license evidence in `data/media_licenses.json`. Asset folders are present and ready for GitHub mobile uploads. DO NOT put passwords or restricted media in this repository. The pilot can then be restarted from **Actions → Pilot Full Video** and will create a draft private release, not a TikTok post.
