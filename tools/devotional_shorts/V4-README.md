# Gita 12.9 V4 cinematic review
This is a **review-only** path. It does not dispatch workflows, post, spend
credits, change schedules, or alter the original V3 assets. V3's still-photo
renderer is not imported or called by V4.

1. Obtain the original timed V3 Sanskrit, Nepali, Narration, Bansuri, Tanpura
   and Ambience WAVs, the approved SRT (rename to approved.srt), the timeline
   receipt (timeline.json), and captions.ass (rename to source.ass).
   Keep these in a private asset directory. v4_audio_lock.json identifies
   the exact inputs by SHA-256.
2. Run with Python 3.12+, numpy, scipy, and FFmpeg/FFprobe with libass and
   Noto Sans Devanagari Bold:
   `python audio_v4.py ASSETS OUTPUT v4_audio_lock.json`.
   The voice tracks are byte-identical to V3's timed WAVs. The only
   demonstrated artificial delays were in the bansuri stem. They are reversed
   before remastering, not applied to the voice. Subjective vocal room tone is
   not certified by this procedure.
3. v4_scene_plan.json documents the 12-shot brief. It deliberately cannot pass
   admission as submitted. Supply actual 9:16 clips with native 24 or 30 fps,
   exact frame counts and SHA-256, plus genuine per-shot review for motion,
   identity continuity, no image warps, physical motion, framing, rights,
   and speech sync or off-screen narration. Valid source_kind values are
   recorded_footage, generated_video, and rigged_3d. A metadata label or
   freeze check alone cannot verify performance.
4. Run `python cinema_v4.py REVIEWED_MANIFEST ASSETS OUTPUT v4_audio_lock.json`.
   The preview is 540×960 at the input cadence, with the complete 68-second
   soundtrack and existing Devanagari captions. The optional `--final` path
   requires explicit review approval recorded in the manifest and verified
   footage at 1080×1920 or higher. No publication logic is included.
5. Watch the entire render and check audio, subtitle safe zone, mouth timing,
   anatomy, costume continuity and wick-attached flame. The machine receipt
   is not final approval.

Run regression tests with `python -m unittest discover -v -p test_v4.py`
from this directory. No movie, narrator, or production workflow is bundled.

## Recovering the existing mastered soundtrack

If the original working stem directory is unavailable, the private Library retains
`Gita-12-9-Original-Narration.wav`, `V4-soundtrack.wav` and `V4.srt`.
Keep all three in the private ASSETS directory. For a fresh preview output directory:

`python cinema_v4.py REVIEWED_MANIFEST ASSETS OUTPUT v4_audio_lock.json --recovered-master`

The recovery path checks the archived master hash, original narration and SRT hashes,
68-second PCM contract and measured mastering levels. It reconstructs only dialogue
captions in the existing safe area; the original ASS title/closing overlays are not
reconstructed. This is a review-only path: it still requires all twelve genuinely
moving reviewed shots, does not resynthesize speech or approve publication, and
cannot run with --final. No private audio is committed.
