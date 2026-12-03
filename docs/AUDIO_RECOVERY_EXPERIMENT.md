# Phase 3 — held audio recovery experiment

The previous real screening run 46999890306 showed Sanskrit transcript mismatch and Nepali CER 41.7–67.7%. One transcript repeated a token many times. These are recognition results, not proof that the original reader made errors. The existing release gate remains untouched.

This experiment compares the original offline VITS voice against Kala and Barsha, using the same four scripts and two pinned Whisper model sizes. The Kala package is version and wheel-hash locked; the model revision is checked and model assets hashed. The model card reports CC BY-SA 4.0; production output rights and attribution still need review. The package is an experimental dependency, installed only in the read-only held workflow, not in the production renderer. No paid API, credentials, or public posting. A stronger ASR model and repetition guard may reduce decoder artifacts; they cannot certify pronunciation or naturalness. Existing CER thresholds remain unchanged.

The exact original human Gita 2.64 chant remains unmodified. Reversed and silent copies are negative controls only. The original is not approved by a successful negative control. A verified positive human reference and calibrated timing and accent validation remain necessary. No Sanskrit TTS or forced reference transcript. No daily owner listening requirement is added.

Sources:
- https://pypi.org/project/kala-tts/0.1.4/
- https://huggingface.co/ampixa/real-nepali-v0.2-kala
- https://huggingface.co/Systran/faster-whisper-medium
- https://github.com/mukudahal/MANTRAS-TIKTOK/actions/runs/46999890306

The report and WAVs are held in the existing workflow artifact. Do not promote a model until real measured results, independent pronunciation evidence and rights checks justify it.

Run 47094865019 failed at the moving-main comparison after the baseline and package installation passed. Fix: resolve full immutable commits and bind the package download calls to the previously hashed local assets; do not accept a different main revision. Added allowlist and missing-file rejection tests. A successful execution still does not equal production audio approval.

Run 47096207944 succeeded technically; all 24 narration checks failed acceptance. Medium ASR mean CER: baseline 46.25%, Kala 43.76%, Barsha 41.24%. Sanskrit original 6.49%; reversed 85.71%; silence 100%, both rejected. This does not certify the chant or determine voice errors independently. Next held calibration compares generic recognizers to the pinned Nepali-specific NepTrans CTranslate2 model and eight distinct human FLEURS Nepali test recordings, with mismatched references as negatives. Human controls measure recognition limits; do not relax the 5% threshold or certify naturalness from them. FLEURS is CC BY 4.0, Google attribution recorded. NepTrans declares Apache 2.0 weights and records separate source-data terms; evaluation only. Sources: https://huggingface.co/DontHash/neptrans-v4-ct2 and https://huggingface.co/datasets/google/fleurs. No new production dependency, cloud API or public posting.
