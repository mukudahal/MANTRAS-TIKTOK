# Production phase status

The studio is being upgraded in order. Public publication remains disabled.
A phase is complete after verification on its PR and merge into `main`.

| Phase | Status | Evidence |
| --- | --- | --- |
| 0 · Audit and baseline | [x] | [PR #1](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/1) merged. [Registry CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46942807259) and [safety CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46942807273) passed on main. |
| 1 · Scripture pipeline | [x] | [PR #2](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/2) merged at `9062ddd` after [registry CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46948588511) and [safety CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46948588590) passed. 69 verified shlokas, 61 eligible for media preparation, and 8 held. |
| 2 · Nepali story and screenplay engine | [x] | [PR #3](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/3) merged at `837d24d`. [Registry CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46950871156) and [safety CI](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46950871182) passed. Two pilot episodes at 100 s and 102 s planned. |
| 3 · Sanskrit chanting and Nepali voice | [!] | [PR #4](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/4) merged at `3a71651` after [registry](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46953586134), [safety](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46953585520), and [motion](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46953464131) passed. Offline Nepali and mastering are on main. The [Sanskrit intake](AUDIO_PIPELINE.md#sanskrit-hold) still needs a qualified review of the exact licensed audio and its phrase cues. [PR #5](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/5) hardens the gate and records candidate sources; merged at `9186834` with [registry](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46962618555) and [safety](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46962618507) checks passing. The Gita 2.64 template remains deliberately unapproved; a hash-checked review-packet workflow prepares exact audio and instructions. [PR #6](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/6) merged at `fd53da0` after [74 registry tests](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46967423041), [safety and 10 motion tests](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46967422955), and [original WAV download and checksum verification](https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46967423077) passed. Sanskrit and Nepali listening evidence remains outstanding; offline VITS is the selected evaluation voice. [PR #7](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/7) installs missing FFmpeg/ffprobe for the voice benchmark and adds fail-closed offline preview routing; cloud providers are not enabled. |
| 4 · Cinematic 3D animation and benchmarks | [ ] | Pending. |
| 5 · Near-duplicate prevention | [ ] | Pending. |
| 6 · Rights and quality gates | [ ] | Pending. |
| 7 · Publishing | [ ] | Pending. |
| 8 · Reliability | [ ] | Pending. |
