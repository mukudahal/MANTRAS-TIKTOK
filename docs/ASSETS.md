# Required licensed source media

Do NOT upload copyrighted recordings or other people's photographs without permission.

A verified mantra entry requires these optional-to-library / mandatory-to-render keys:
- `chant_file`: e.g. `assets/chanting/rigveda_1_164_39.wav`. Use a permitted recording by an authentic Sanskrit chanter.
- `background_file`: e.g. `assets/backgrounds/temple.jpg`. Use a genuine photo or properly licensed scenic footage still.
- `music_file`: e.g. `assets/music/tanpura.mp3`. Optional, may be omitted for a silent bed.

Each file needs matching metadata in `data/media_licenses.json`:
```json
{
  "assets/backgrounds/temple.jpg": {
    "license": "CC-BY",
    "creator": "Photographer's name",
    "evidence": "Exact source and license URL",
    "notes": "Include attribution in post caption as needed"
  }
}
```
Allowed labels: CC0, CC-BY, PUBLIC_DOMAIN, LICENSED_WITH_PERMISSION. Rights must cover intended TikTok use and any required credit must be displayed. No unlicensed media may enter the production stage.

Voice note: Edge-TTS is an unofficial interface to an online Microsoft speech service, not a guaranteed forever-free commercial voice license. Production use is blocked pending verification of permitted use, network reliability and human listening approval.
