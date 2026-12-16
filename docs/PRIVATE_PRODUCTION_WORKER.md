# Native 4K worker integration

This change adds a native 2160x3840, 30 fps Cycles shot renderer and a private
approved-inbox intake/delivery tick. It does not create characters, validate
owner voices, issue approval receipts, deploy compute, or enable publishing.
The current public repository must not be connected to a secret-bearing
self-hosted Actions runner. Use a trusted isolated host pulling pinned main.

## Render an authored shot

Restore the voice vault and install the pinned model and Blender as documented
in PRIVATE_VOICE_INFRASTRUCTURE.md and scripts/prepare_blender.sh. Use a private
directory (0700) outside the repository. Supply a trusted self-contained,
animated .blend with packed assets, explicit camera and no compositor.
For example:

```sh
umask 077
python -m src.native_shot_render --root "$HOME/mantras-private/render" \
  --blend "$HOME/mantras-private/render/shot01.blend" \
  --blender /private/path/blender --first 1 --last 120 --backend OPTIX
```

CUDA and explicit CPU are also supported; GPU failure does not silently fall
back. Rendered frames are checkpointed by scene, renderer, device settings and
Blender binary identity, verified at native dimensions, and encoded without
scaling. A real render benchmark on the selected worker is required. The output
is HELD and needs visual review. Use src.production_shots to assemble reviewed
shots with a validated soundtrack. Never manufacture review flags.

## Intake and scheduling

A trusted reviewer must atomically place each complete approved bundle at
WORKER_ROOT/approved-inbox/CONTENT_ID/{video.mp4,review.json}, with directory
mode 0700 and files 0600. Stage in a hidden temporary directory first, then
rename. The review must meet video_reserve and daily_editorial contracts.
The tick uses the existing reserve and durable ledger, not a new posting path.
It reports the local unqueued shortfall; actual rendering and calibrated
voice review are upstream requirements, not implemented by this tick.

```sh
umask 077
python -m src.private_production_worker --root "$HOME/mantras-private/worker"
```

Run periodically on the private host with the same root and a protected
BUFFER_API_KEY and BUFFER_CHANNEL_ID environment. Initialize the delivery ledger
only once after verifying no previous state exists. The checked-in technical
release hold remains unchanged. No credentials, private recordings, or model
cache should be committed or uploaded to public CI. Do not enable release until
historical reconciliation, actual four-video qualification, sustainable render
throughput and worker restart/delivery recovery are established.
