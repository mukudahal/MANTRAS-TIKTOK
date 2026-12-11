# Production source registry

Only the following existing repository-backed editorial sources may be used for the currently admitted scripts. This is a registry of existing provenance, not a new independent doctrinal or voice approval. Do not add verses, translations or pronunciations from unreviewed material. Preserve exact source text, edition/revision, rights, and review evidence. Add sources through a reviewed PR before use.

| Material | Existing source | Repository record |
|---|---|---|
| Gayatri, Rigveda 3.62.10 | [Sanskrit Wikisource, Rigveda 3.62](https://sa.wikisource.org/wiki/ऋग्वेदः_सूक्तं_३.६२); [UT Austin Rigveda Book 3](https://lrc.la.utexas.edu/books/rigveda/RV03); [Wisdomlib reference](https://www.wisdomlib.org/hinduism/book/rig-veda-english-translation/d/doc832206.html) | [verified mantra](../data/verified_mantras.json), [rebuild plan](../data/gayatri_rebuild_plan.json) |
| Bhagavad Gita, admitted verses only | [Pinned Sanskrit transcription](https://github.com/gita/gita/blob/c6fce39595445768876ddbb8d1268a9c935e1d2b/data/verse.json), [license](https://github.com/gita/gita/blob/c6fce39595445768876ddbb8d1268a9c935e1d2b/LICENSE), [IIT Kanpur verse reference](https://heritage.iitk.ac.in/SBG/2.47) | [catalog](../data/scripture_catalog.json), [verification record](SCRIPTURE_CATALOG.md); each entry's exact citation and review status apply |
| Nachiketa episodes 1–2 | [Katha Upanishad, Max Müller 1884, First Adhyaya](https://en.wikisource.org/wiki/Sacred_Books_of_the_East/Volume_15/Katha-upanishad), public-domain historical edition consulted for facts | [source beats](../data/stories/nachiketa.json), [story plan](../data/story_plans/nachiketa.json); original Nepali retelling, not a quoted translation |

Existing Nepali paraphrases and retellings must retain their source references and undergo accuracy review before production. The Gayatri traditional invocation is distinct from the canonical Rigveda verse. No new pronunciation is authorized by this registry. No audio or visual license is granted by textual source rights.

Other preserved editions and discovery candidates are not automatically approved for production. See [source discovery](SOURCE_DISCOVERY.md), [edition preservation](STEP_1_FINAL_EDITIONS.md), [Vedic supplement](STEP_1_VEDIC_SUPPLEMENT.md). Source gaps, rights-unclear texts and doctrine-pending entries remain held. An exact independent pinned-source comparison in CI is still required; this document alone does not prove that check.
