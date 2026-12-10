# Approved Gita 12.9 steady edition

This is the approved 68-second cut: 12 steady compositions, the original
Sanskrit and Nepali performances with acoustic restoration, audible bansuri
and tanpura under dialogue, and unchanged timed captions. No image transforms,
fake blinks, extra scenes, new narration or generated footage are enabled.

The public repository contains code and checksums only. Keep the approved MP4
and rebuild input kit private. This tool never accesses a publishing account
or changes the schedule. It is not an automated daily workflow.

For an exact copy of the approved file:

    python render_steady.py Gita-12-9-Steady-Edition.mp4 --approved-mp4 /path/to/approved.mp4

For an offline rebuild, extract the separately delivered input kit:

    OPENBLAS_NUM_THREADS=1 python render_steady.py Gita-12-9-Steady-Edition.mp4 --assets /path/to/private-assets

The verified render stack uses Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0,
Pillow 13.0.0, FFmpeg 7.1.6-0+deb13u1 with libx264/libass, and Noto Sans
Devanagari Bold. Different builds or font files can produce different output
bytes. The rebuild rejects any result that does not match the approved
SHA-256; the copy mode preserves it exactly without transcoding. Neither mode
will overwrite an existing file. The cut is 1080×1920 at 24 fps using the
existing artwork, not native animated footage.

Run local regression tests with `python -m unittest -v` from this directory.
Additional shots belong in a separately reviewed future edition, never
silently inserted into this approved cut.
