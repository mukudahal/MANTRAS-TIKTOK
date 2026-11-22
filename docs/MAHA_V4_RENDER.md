# V4 color-motion render (NOT LIVE)

This version corrects the previously rejected *slow/wrong* Sanskrit chanting by
refusing unverified source audio. It also pairs a separate original, colored,
moonlit-Shiva visual to each actual spoken Sanskrit phrase.

## Before a full MP4 can render
1. Provide a legally reusable, full human Sanskrit recital at
   `assets/chanting/mahamrityunjaya_reviewed.wav`.
2. Review actual Sanskrit pronunciation, words, sound quality and usage rights.
   Record the exact approved SHA256 and four audible phrase cue boundaries
   in `data/maha_v4_chant_review.json`. Approvals remain false by default.
3. Create four **original** high-resolution colored images following
   `data/maha_v4_storyboard.json` and put them in the specified paths.
   Images must have color and be >=1.3x a 1080x1920 frame.
4. Supply four natural human Nepali narration files at
   `assets/narration/maha_meaning_01.wav` ... `04.wav`,
   **or** set `SAGAR_PREVIEW_PERMISSION=true` as a GitHub repository variable
   and use the `sagar-preview` option for private-only tests.
5. For an instrumental soundtrack, an optional
   `assets/music/approved_tanpura.wav` needs matching
   `assets/music/approved_tanpura_license.json`.

## Output
`python -m src.maha_v4_video --narration-mode human`

Requires FFmpeg, Python `requirements.txt` + `requirements-motion.txt`
and Noto Devanagari fonts.

Video: 1080x1920, 30fps, H.264/AAC; full-color float Ken Burns and
ambient beams and embers, separate scenes mapped to chant cues.
Captions are Devanagari-RAQM-shaped, font verified, with lower-third
typewriter appearance. Human chant stays at 1.0x pitch and tempo, unaltered.

`--preview-seconds 5` renders only a small private video for QA,
not a TikTok post. For full duration, omit the preview flag.

Manual workflow:
`Actions -> Maha V4 - reviewed human chant color motion preview ONLY`.
No daily schedule or TikTok publishing is activated. No other project
or FPL VORTEX workflow is touched.
