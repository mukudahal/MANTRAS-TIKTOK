# Step 1 supplemental source acquisition — OPEN

2026-12-04. Previous 4,892-file verified archive remains intact on main and private cloud backup. No other steps or posting flags changed.

Additional source: Oliver Hellwig, Digital Corpus of Sanskrit (2010–2024), pinned CoNLL-U release. The source readme expressly declares CC BY 4.0. Preserve exact files and license readme, with Git blob SHA-1 and per-file SHA-256, URL, timestamp and attribution. The source has 2890 selected files (82239828 bytes), including both Atharvaveda recensions, several Yajurveda recensions, Rigveda and two Skanda Purana portions. These are source inventory counts, not independently verified full scripture recensions. Acquire into a separate immutable draft release, restore and verify offline. No paid services.

Run `python -m src.step1_vedic_supplement acquire output/vedic`; verify using `python -m src.step1_vedic_supplement verify output/vedic/vedic-supplement.zip`. Rollback: retain prior main/archive unchanged, revert only supplemental commit if necessary. Never delete a verified earlier archive.

Remaining holds: complete modern 31-chapter Nepali Swasthani edition not rights-cleared; the British Library EAP272/1/2/169 manuscript and Commons 15-page images are Nepal-public-domain labeled but completeness and applicable cross-border rights are not established. No modern unlicensed Swasthani app text imported. Markandeya 37 and Brahmavaivarta missing chapter remain unresolved. Skanda is a partial corpus, not all recensions; White Yajurveda DCS coverage limited. No claim of full Step 1 closure.
