> Historical evidence: the owner has discontinued voice cloning and rejected the cloned samples. Do not run clone generation or activate these profiles. Private backups are retained inactive. The current direction is [male devotional audio](MALE_DEVOTIONAL_AUDIO.md).

# Checkpoint 2 — voice model qualification

**Status: COMPLETE for model selection and static qualification, December 3, 2026.**
Selected for the next private inference trial: **openarcane/Volt-TTS** at revision
`57319e57c7dd9643e82e8021668c8e1aaec1187c`. Production approval remains **false**.

This closes numbered checkpoint 2: identify a zero-license-fee,
commercial-compatible cloning candidate with evidence for both languages and
review application and weight terms separately. It does not close checkpoint 3
(private deployment), 4 (owner samples/profiles) or 5 (speech acceptance).
Measured runtime and sustainable free computing are deployment requirements,
not results of this metadata review. Reopen model selection if the trial fails.

## Selection evidence

| Check | Verified evidence | Result |
| --- | --- | --- |
| Model license | Pinned author's README explicitly states Apache-2.0 in its license section as well as metadata | Pass for published weight terms; no license fee stated |
| Languages | Actual config: `talker_config.codec_language_id.nepali=2516`, `sanskrit=2519` | Pass for static interface coverage |
| Owner conditioning | Base model mode; pinned Qwen `generate_voice_clone` accepts `ref_audio`, `ref_text`, `language` and rejects missing reference/prompt | Pass for interface contract; not tested with owner audio |
| Base and codec | Qwen base repository declares Apache-2.0; Volt's codec config and expected weight pointer match that base | Pass for published component provenance |
| Application code | Qwen runtime full Apache-2.0 LICENSE inspected independently of weight declarations | Pass |
| Optional normalizer | OpenArcane full Apache-2.0 LICENSE and Unicode License v3 NOTICE inspected | Pass with notices retained |
| Training-source terms | Rasa, SYSPIN and LibriTTS-R primary-source license/access terms reviewed | CC BY 4.0 attribution records below |
| Reproducibility | Exact source/model revisions, metadata hashes and expected LFS weight hashes recorded | Pass; actual weight bytes not downloaded or hash-verified |

The explicit model license statement, not merely a search snippet or SPDX tag,
is the weight-license evidence. Neither Volt nor the base snapshot includes a
standalone LICENSE file. Their author-published README declarations identify
Apache-2.0; the runtime repository separately supplies the full license text.
This review does not invent a separate weight-license artifact or certify
undocumented rights outside the published grants.

Public artifact identities, direct-package license records and 11 passing static
checks are in [the qualification record](../data/voice_model_qualification.json).
It contains no personal voice, embeddings, provider IDs or credentials.

## Pinned components

| Component | Repository | Reviewed revision |
| --- | --- | --- |
| Selected weights/text tokenizer/codec | [Volt-TTS](https://huggingface.co/openarcane/Volt-TTS/tree/57319e57c7dd9643e82e8021668c8e1aaec1187c) | `57319e57c7dd9643e82e8021668c8e1aaec1187c` |
| Declared base and codec reference | [Qwen base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/tree/fd4b254389122332181a7c3db7f27e918eec64e3) | `fd4b254389122332181a7c3db7f27e918eec64e3` |
| Runtime code | [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS/tree/022e286b98fbec7e1e916cb940cdf532cd9f488e) | `022e286b98fbec7e1e916cb940cdf532cd9f488e` |
| Optional text normalizer | [OpenArcane](https://github.com/openarcane-ai/openarcane/tree/82616c391228a892485128b5ce3b92075f5cde85) | `82616c391228a892485128b5ce3b92075f5cde85` |

Base revision means the inspected published reference snapshot, not proof that
this was the trainer's historical base revision. The model author identifies
the base by repository; the exact historical training commit is not documented.

Expected weight SHA-256 values come from immutable Git LFS pointers:

| File | Expected bytes | Expected SHA-256 |
| --- | ---: | --- |
| `model.safetensors` | 4,043,216,528 | `a316c8eccf4ae863893ae5f92f0226a49ab8b11634ee726c438e3f4d84987d34` |
| `speech_tokenizer/model.safetensors` | 682,293,092 | `836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258` |

The two weights total 4,725,509,620 bytes (about 4.40 GiB), before text-tokenizer,
packages, caches and outputs. Pointer files are not model weights.

## License and notice handling

See [source acknowledgements and deployment obligations](VOICE_MODEL_NOTICES.md).
No training corpus was downloaded and no gated dataset-access agreement was
accepted on the owner's behalf. The reviewed source terms identify attribution
requirements; their existence does not supply permission to clone dataset
speakers. Only the owner's separate private recordings may condition this trial.

Direct package archives were inspected without installing a model. Samples:

| Package/version | Inspected terms |
| --- | --- |
| qwen-tts 0.1.1; transformers 4.57.3; accelerate 1.12.0; gradio 6.0.2 | Apache-2.0 |
| einops 0.8.1; onnxruntime 1.23.2 | MIT; ONNX Runtime also includes third-party notices |
| librosa 0.11.0 | ISC |
| soundfile 0.13.1 | BSD-3-Clause wrapper; bundled libsndfile LGPL-2.1 notice |
| sox 1.5.0 Python package | BSD-3-Clause; not a license assessment of a separately installed SoX executable |
| torchaudio 2.8.0 | BSD-2-Clause |
| PyTorch v2.8.0 source LICENSE | BSD-style redistribution and non-endorsement conditions |

These samples establish published direct-component terms, not an installed,
resolved environment lock or a complete redistribution audit. Checkpoint 3 must
retain the actual environment's native-library/transitive notices and pin its
resolved versions. No native binaries or software container are redistributed
by this checkpoint.

VoiceStudio's [pinned application notice](https://github.com/debpalash/VoiceStudio/blob/7064c9ef9df3e4a4b02e940a619db991be752ced/LICENSE-NOTICE.md)
allows commercial application use under AGPL-3.0 and keeps weight terms separate.
Its optional paid license is not needed for the planned private evaluation.
**Volt integration with VoiceStudio has not been demonstrated.** The qualified
inference interface is the pinned Qwen runtime; do not claim that the earlier
VoiceStudio installation automatically supplies this engine or a production adapter.

## Alternatives and limits

- OmniVoice remains excluded from the commercial-compatible path: its author
  distinguishes Apache-2.0 code from CC-BY-NC pretrained weights.
- Swarlekha's published scope is Nepali/English, so it does not establish a
  single-engine Sanskrit solution.
- Volt is a preview release. Its published eight-language benchmark omits
  Sanskrit and Nepali. Language IDs and license qualification do not establish
  native accent, owner identity, pronunciation, chant rhythm or quality.
- Built-in Arjun/Meera profiles are not selected and must never be a fallback.
  All existing generic-generation and release holds remain in force.

## Handoff to checkpoint 3

The author documents roughly 8 GB CUDA VRAM. Current workspace checks found
about 9.7 GiB host RAM and no Docker/nvidia-smi executable; supported GPU
inference is not established. CPU execution and memory/throughput have not been
measured. Zero-cost weights do not provide free persistent GPU hosting.

1. Establish a persistent private host using available resources without purchases;
   measure memory/storage and confirm a supported device. Do not assume free
   cloud-GPU availability. A CPU route requires a real feasibility benchmark.
2. Download the exact snapshot, verify actual weight hashes, retain licenses and
   notices, resolve/pin the environment and disable telemetry/network access
   during inference where supported.
3. Load a verified local snapshot. The inspected wrapper loads model and processor
   separately, and its processor call does not forward arbitrary revision kwargs;
   passing a remote revision once is insufficient to prove all files are pinned.
   Check local-only/offline behavior before supplying private audio.
4. Add authenticated local access, private storage/backups and failure recovery.
   No public Actions artifacts, public inference endpoint or generic fallback.

Then checkpoint 4 prepares separate owner references/transcripts, creates both
master profiles and generates actual MP3s. Checkpoint 5 validates their identity,
complete words, accent and Sanskrit delivery before production integration.
