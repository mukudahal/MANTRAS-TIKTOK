# Devotional Shorts renderer (review-only)

This optional local tool does not call Buffer, change the release hold, or publish. It is separate from the daily TikTok workflow. The rendered Gita draft requires review before promotion. Use authorized audiovisual assets only. No user media, private receipts, voice samples or generated media are in this directory.

## One script and timeline
Edit each entry in `script.json`: stable ID, language, scene association and exact words to be spoken. `speak.py` reads that script in one continuous pass, using the configured Nepali review voice. It requires the optional `edge-tts` package, an available free endpoint and a trusted certificate bundle; it does not clone a voice. A different, matched Nepali voice is used for this review, not the Sanskrit performer. Do not enable this review voice in the production system without separate approval.

The provider word boundaries must match the canonical Nepali script exactly. The renderer shortens verified quiet gaps, maps the surviving word timings through the tempo adjustment, and builds screen captions and SRT from those same words. The original licensed Sanskrit source is one reading: create the named `chant-retimed.wav` only from a verified recording and populate clip ranges from that audio. Do not enter the same verse take twice. For Bhagavad Gita 12.9, the reference is the IIT Kanpur Gita Supersite; original chant audio is Dhruv Jaradi’s *Bhagavad-Gita_Audio* (Apache-2.0), ID 12_9, selectively retimed without pitch shifting. The sample manifest uses separate local file paths for the audio inputs and four AI-art boards.

## Run locally
Python 3.10+, numpy, Pillow with RAQM; FFmpeg with libass and Rubber Band; fontconfig and Noto Sans Devanagari Bold.
Run in the episode directory containing the manifest and assets:
```sh
python render.py episode.json --mode draft
python -m unittest -v test_renderer.py
```
After approval, `--mode final` renders at 2160×3840 at 30 fps from source art (not a native-4K claim). The preview is 480×854 stored geometry with exact 9:16 display aspect. Use new source artwork when native detail is required.

Outputs: vertical MP4, synced SRT, canonical speech/shot timeline with measured start and end times and motion types, music and narration stems, and mix. The audio preflight rejects missing speech, text/boundary mismatch or a long isolated Nepali gap. Frame inspection and competent language listening review are still required. Motion consists of localized mesh-style warps, masked feature motion, and camera motion. It is not a full character rig or phoneme-aligned lip sync. No renderer mode publishes.

Sources: https://heritage.iitk.ac.in/SBG/12.9 and https://huggingface.co/datasets/JDhruv14/Bhagavad-Gita_Audio
