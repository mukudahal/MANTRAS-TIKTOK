# Phase 1 scripture catalog

The editorial inventory holds source-verified Sanskrit and original Nepali meanings.
The production catalog still requires approved media. The 5:00 AM Nepal slot can
draw from this inventory as each verse gains a complete, reviewed bundle.

| Inventory at the Phase 1 baseline | Count |
|---|---:|
| New source-verified Bhagavad Gita shlokas across seven chapters | 69 |
| Eligible to enter media preparation based on text status | 61 |
| Held for doctrinal or contextual review | 8 |
| Production bundles created | 0 |

The existing Gayatri record remains in the production registry under its original
ID. The updated ingest path can add its missing media fields in place and preserves
its verse identity and publication history. If an incomplete legacy record points
to optional music without a production license file, enrichment omits that music.
The legacy image path and unrelated metadata are retained.

## Source and text verification

Each entry cites a chapter and verse at [Heritage IIT Kanpur](https://heritage.iitk.ac.in/SBG/2.47).
Its source manifest also pins the [digital Sanskrit transcription](https://github.com/gita/gita/blob/c6fce39595445768876ddbb8d1268a9c935e1d2b/data/verse.json)
and [repository license](https://github.com/gita/gita/blob/c6fce39595445768876ddbb8d1268a9c935e1d2b/LICENSE).
The catalog carries the ancient Sanskrit text and credits the digital transcription.
No third-party translations, commentaries, or audio were imported. The Nepali
meanings are original editorial paraphrases prepared for this repository.

The seed pass compared the Sanskrit letters and diacritics entry by entry to
the cited IIT pages, ignoring spacing, verse numbering and danda formatting.
The word wraps in verses 2.20 and 2.22 were joined. Verse 3.5 uses IIT's Devanagari
orthography for the consonant cluster. Bhagavad Gita 3.25 and 12.17 were excluded
when a transcription or transliteration check could not be resolved confidently.
IAST was derived from the checked Devanagari and reverse-transliterated to verify
the original letters. These checks establish text correspondence. Listening
review and doctrinal approval are separate.

## Grow the inventory

1. Add an edition under `sources` if its work, attribution, edition, pinned source
   and rights terms differ from existing ones. Use a source eligible for the
   intended distribution and cite the actual edition. For a new work, keep one
   stable work name across its editions.
2. Add one entry per distinct passage in `data/scripture_catalog.json`. Record
   its permanent ID, source ID, exact reference, per-entry citation, category,
   Sanskrit, IAST, two or more phrase/meaning pairs, and Nepali explanation.
   The shared schema also accepts source-backed story records marked
   `original_retelling: true`. Story records are ineligible for morning ingest.
3. Compare the entry to a reliable source before changing `verification_status`
   from `pending` to `verified`. For interpretation-sensitive entries, use
   `doctrinal_review: pending`. A human reviewer records their name and review date
   when changing it to `approved`.
4. Run the catalog command and tests before submitting the PR. The loader rejects
   repeated IDs, repeated references within a work and repeated normalized Sanskrit.
   Grow to 365+ by repeating this review process with additional licensed editions
   and traditions. Keep source verification out of the scheduled publishing job.

## Prepare an approved entry

```bash
python -m src.scripture_catalog
python -m src.scripture_catalog --id bhagavad_gita_2_47
python -m src.ingest prepare --catalog-id bhagavad_gita_2_47
python -m src.ingest promote bhagavad_gita_2_47 --text-verified
```

Before prepare, put the human chant under `incoming/chants/<id>.<ext>`,
the scene images under `incoming/scenes/<id>/`, and reviewed Nepali MP3s
under `incoming/narration/<id>/` as `1.mp3`, `2.mp3`, and so on. The curated
route copies these local files and leaves voice generation to the separately
reviewed audio pipeline.

Before promote, check the exact source words, listen to the whole chant and
review the phrase cue times and recording rights in
`data/chant_reviews/<id>.json`. Keep recording and narration rights evidence
with the production materials. Promotion rechecks the candidate against the
current editorial entry and uses the existing chant, timing, and visual gates.
The upcoming audio and rights phases supply the production audio review flow
and the full per-asset release manifest.

## Verification

Python 3.11 passed 55 main tests and nine motion tests on the Phase 1 change.
The credential-free dry run reported zero production-ready bundles and zero
publication reservations. See [PR #2 checks](https://github.com/mukudahal/MANTRAS-TIKTOK/pull/2/checks)
for hosted results.
