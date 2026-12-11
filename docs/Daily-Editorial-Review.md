# Inspect the daily shloka and story plan

Run the read-only preview from the repository root:

```sh
python -m src.daily_editorial
python -m src.daily_editorial --ledger /path/to/reviewed-delivery-rows.json
```

The preview prints the actual verified Sanskrit, Nepali explanation, the next
episode's spoken script and beat list, and the actual daily render settings.
Without a ledger, it previews an empty delivery history. It never makes a
Buffer request, generates a clip or publishes. Do not put real ledgers in Git.

- Mornings: pick an unused, approved reserve item matching the verified verse
  catalog. Preserve the existing protections against reused canonical text
  and identical files. If the catalog or reviewed inventory runs out, stop.
- Evenings: use the next episode in the explicitly curated story order in
  data/daily_editorial.json. Wait for a verified sent receipt before selecting
  the following evening episode. Keep the same story through its finale, then
  move to the first episode of the next configured story. Do not skip ahead.
- Visuals: the trusted review receipt binds the exact script checksum to its
  ordered scene beats and records the SHA-256 of each scene asset. Reject
  repeated scene assets, omitted or mismatched beats, and still-image motion
  effects. New compositions can use the same approved characters and styling.
  The code validates review evidence; it does not invent or judge imagery.
- Render admission: the existing reserve requires 2160×3840 vertical, 30 fps,
  H.264 and AAC; 30–60 s morning and 60–180 s evening. The daily profile still
  has burned-in subtitles disabled, unlike the separately approved Gita
  cut. The Gita sample and approved-cut renderer are not modified.
- The approved daily series list currently contains only Nachiketa (two
  episodes). The morning planner now includes Gayatri and the existing validated Gita
  inventory, excluding doctrinal holds. This is script eligibility only,
  not approval of audio, visuals, or a finished video. More reviewed story
  episodes and private production media are still required. The release stays held.

A reviewed MP4 must carry the existing reserve receipt and an additional
`daily_scene_review` with a reviewer, the preview's `script_sha256`, and
ordered `scenes` records. Every scene specifies `beat`, `sha256`,
`source_kind` (recorded_footage, generated_motion, or rigged_motion),
and true review flags `matches_beat`, `style_continuity`, `usage_rights`.
Verify those flags from the actual assets before signing the private receipt.
