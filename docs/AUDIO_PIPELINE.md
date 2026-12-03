# Phase 3 narration and mastering

The local Nepali backend is Dragneel's VITS model. It runs on CPU, verifies
the checkpoint and configuration with SHA-256, and uses PyTorch's restricted
weights loader. The installer pins the model and runtime revisions. The
generator download is 436.6 MB (decimal). Normal CI runs deterministic
tests with synthetic audio and leaves the model out of its dependency set.

## Reproduce the offline comparison

Use an isolated Python 3.11 environment with a C compiler, Git, curl and FFmpeg.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1
python -m pip install numpy==2.4.6 scipy==1.17.1 Cython==3.3.2
bash scripts/prepare_nepali_voice.sh output/nepali-voice-cache
python -c 'from src.voice_sample import SAMPLE; print(SAMPLE)' > output/nepali-voice-script.txt
python -m src.offline_voice --script output/nepali-voice-script.txt \
  --vits-repo output/nepali-voice-cache/vits --model-dir output/nepali-voice-cache \
  --output output/nepali-vits.wav --ssml output/nepali-vits.ssml
```

The renderer follows the same rate, sentence pauses and pronunciation
aliases as the emitted SSML. Aliases apply to complete names in Nepali
narration. Sanskrit chant text and recordings remain outside this renderer.
Use the WAV directly in the audio production path or encode an MP3 for
the existing per-phrase ingest convention.

| Same-script comparison | File duration | Integrated loudness | True peak |
| --- | ---: | ---: | ---: |
| Existing Sagar MP3 | 18.648 s | −23.19 LUFS | −3.76 dBTP |
| Offline VITS evaluation MP3 | 15.552 s | −14.41 LUFS | −1.93 dBTP |

The MP3s use different mastering. These are measured file properties.
The existing Sagar clip stays an evaluation reference until its service
and usage rights are established. The offline preview credits Dragneel
and Google LLC OpenSLR 43, and is shared under CC BY-SA 4.0.

## Pilot narration timing

Both Nachiketa episode scripts were synthesized locally on CPU, then
measured with FFprobe and checked against their screenplay duration budget.

| Episode | Planned video | Measured narration | Local synthesis wall time |
| --- | ---: | ---: | ---: |
| 1 | 100 s | 86.712 s | 26.38 s |
| 2 | 102 s | 86.646 s | 26.85 s |

The samples were measured for duration and loudness. Pronunciation and
performance quality have yet to be independently confirmed.

## Mastering

The shared FFmpeg path splits the voice signal so it can drive
music ducking and also remain present in the final mix. It accepts an optional
time-aligned SFX stem and limits the mix to the original voice duration.
Two-pass measurement targets −14 LUFS and −1.5 dBTP. The music and SFX test
uses synthetic tones. Production audio still requires rights evidence.

## Sanskrit hold

The CC0 Gayatri file checksum agrees with Wikimedia metadata, and
FFprobe measured 20.924 s. Its source identifies the work and creator.
It does not document pronunciation, verse-exact words or phrase cues for the
registered Rigveda excerpt. The original CC BY-SA 4.0 Bhagavad Gita 2.64
WAV matched the publisher's checksum and measured 15.448 s. Its source
title matches the first words of the verse. Its TimedText page provides
no verified phrase cues, and pronunciation remains unchecked.

The Gita audio dataset declares Apache-2.0 and aligns recordings by
verse. Its documentation does not identify the recording provenance
or show that the compiler can grant reuse rights for the recordings. The Matheson
Trust names a human performer for its Gayatri recording, but publishes
it with a copyright notice and no established reuse grant. The IIT Bombay
speech corpus carries noncommercial terms. Those sources remain held.

The chant gate checks the exact audio hash, human pronunciation and
words, rights, timing and one cue per Sanskrit phrase. It rejects
non-finite and Boolean cue times, invalid probe durations and malformed
review records. Keep the references held until a qualified source
provides evidence for the specific recording. Sanskrit is supplied by
a verified original recitation.

See [the audio-source manifest](../data/audio_sources.json) for cited origins,
licenses, hashes and hold reasons.

## Additional human-recording candidates and review intake

The [Vāgdhenu original chant corpus](https://huggingface.co/datasets/prathoshap/vagdhenu-data) documents 1,467 clips, one reciter (the author), original recordings and CC BY 4.0 licensing. It is classical non-Vedic chanting, not verified Vedic svara. No currently eligible registry match or clip-level review has been established. The separate synthesized model output is not an original human recording.

The [Su-śrotā dataset](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data) declares CC BY 4.0 and includes both recitation and synthetic subsets. Its preview includes a Gita 3.30-like recitation row, but that verse is currently doctrinally held and its transcript has a spelling difference from the registered edition. Do not approve it or infer recording-specific rights from the dataset label alone.

The first reviewer-ready candidate remains Gita 2.64. Use the exact original WAV linked in the manifest; verify SHA-256 `110c180438d55700aca61401040c3cb73c5e9f700e80945b636ad49cf6f65087` before listening. The [held review template](../data/chant_reviews/bhagavad_gita_2_64.template.json) contains the exact catalog phrases and the previously measured asset hash. All review flags remain false, reviewer identity is empty, and timings are null. A qualified human reviewer must supply observed phrase start/end times, word and pronunciation review, and rights evidence including CC BY-SA attribution and applicable adaptation obligations. Keep public-release approval separate. Do not rename or install this template as an approved production review until the actual evidence exists.

### One-command reviewer packet

Run `python scripts/prepare_chant_review.py` or the **Sanskrit held review packet** workflow. The ZIP includes the original WAV, source/license record, unapproved review JSON and reviewer instructions. The bounded download is checked against the published size, SHA-1 and recorded SHA-256. No credentials, synthesis, approval or publishing are involved. A human must supply actual listening evidence; independent Nepali listening assessment also remains outstanding.

## Natural offline voice selection (Phase 3)

Retain the pinned 100k Nepali VITS checkpoint as the primary **evaluation** backend: the author's model card recommends it over 211k for pronunciation and over the experimental VITS2. The collaboration mirror credits Ichigo369 and Dragneel; the original OpenSLR 43 data uses CC BY-SA 4.0. FastPitch v1 is a promising longer-training candidate but its model card declares `other`, and its complete data rights are not established. OpenBible VITS is a potential alternative, not a measured quality winner. No unlicensed or noncommercial-only model is automatically substituted.

The `voice-sample.yml` workflow now renders the same Nepali devotional script at 95% and 100% rate using local CPU inference, records probe measurements and uploads held listening artifacts. It no longer invokes the online Edge service or pushes MP3s to main. No rating of pronunciation/naturalness is inferred from duration, and no sample is approved for publication. The existing online voice module remains for legacy evaluation paths only; the new review workflow uses the offline module directly.

## Zero-spend voice routing

The owner-confirmed preference order is Creative Claw, ElevenLabs, then an offline narration generator. Whisper is speech-to-text (ASR), not TTS; use Whisper/NepTrans for evaluation only. On 2026-12-03 a read-only Creative Claw estimate for the Gita reflection returned 4 credits required and 0 available. Its public offer is finite signup credits, not indefinitely recurring free speech (https://creativeclaw.co/voices/nepali/). ElevenLabs documents free use as noncommercial with attribution and commercial use requiring a paid plan (https://elevenlabs.io/text-to-speech; https://elevenlabs.io/docs/overview/capabilities/text-to-speech). Do not buy credits, open additional accounts to bypass quotas, or use noncommercial-only audio for a potentially commercial project. Cloud providers remain intentionally disabled for autonomous production because a zero-charge adapter with eligible rights is absent. ChatGPT-connected tools are not automatically available to a GitHub runner. The `src.voice_routing` preview entry point selects the checksum-verified offline backend or fails closed; it makes no cloud calls. Future cloud adapters need verified commercial rights, a hard $0 cap, explicit credentials, bounded requests and adapter-level tests before enabling. Offline samples remain held for listening assessment.

## Integrated real-audio benchmark (held)

The `Held integrated audio benchmark` workflow uses the SHA-verified Gita 2.64 original WAV and generates its verified Nepali explanation and both complete Nachiketa pilot narrations using the pinned offline backend. It measures actual loudness and true peak after mastering, checks duration preservation and story budgets, retains the untouched chant and records whether the morning length target is met. There is no music or SFX until cleared assets exist. All output is explicitly held; no chant cues, human listening approval, production license approval or public release authorization are inferred from this test. The report is evidence of technical audio characteristics only.

### Held offline prosody follow-up

PR #16 completed the human-control ASR calibration; mean CER 47.13% small, 35.58% medium, 15.32% NepTrans. None of the tested generated clips passed 5%. The next held run compares VITS 85%/450 ms and 100%/350 ms against the existing 95%/350 ms on all four unchanged scripts, using the same pinned NepTrans model. This is a measured prosody experiment, not a claim of better voice quality. Sanskrit chant remains the untouched original human recording; the 6.49% Sanskrit mismatch remains unresolved. No quality thresholds or publication gates change.

### PR #18 cancellation recovery and new ElevenLabs secret

Run 47134367466 was cancelled, not a demonstrated synthesis failure; registry, safety and listening sample jobs passed. Reuse the completed PR #16 artifact from run 47103366572 for the targeted prosody run instead of rerunning all ASR and voice comparisons. The prior artifact has seven-day retention; if unavailable, recreate the original held benchmark with the full screening workflow before testing. Existing baseline WAV hashes are checked by the prosody script. The new ElevenLabs preflight runs only on main and reads subscription information without generating audio or logging secrets. The owner reports setting ELEVENLABS_API_KEY; actual validity and quota remain unverified until this runs. A restricted key may require subscription read permission. Free-tier audio stays held for noncommercial evaluation with attribution; no credit purchases or paid usage. This check is not a TTS adapter or public release permission. Reference: https://elevenlabs.io/docs/api-reference/user/subscription/get and https://elevenlabs.io/docs/overview/administration/billing.

### Owner feedback — male-only contextual Nepali narration (2026-12-03)
Owner likes the Sanskrit male shloka chanting and background music style, rejects the Nepali narration. Preserve the exact original human recording and its tempo; do not claim which earlier soundtrack was heard or that scripture/accent/music rights were certified by this feedback. For every shloka: sourced speaker, listener, reason/context first (where the source identifies them; otherwise explicitly state the documented context rather than inventing a dialogue), then “यसको अर्थ” or “अर्थात्”, simple spoken Nepali meaning, and a short practical motivational reflection separate from scripture. Male voice only for both chant and explanation; no female fallback. Calm, warm, respectful motivational delivery, not literal robotic translation or Hindi accent. The Gita 2.64 pilot uses the verified verse and Arjuna's question in 2.54. See data/gita_2_64_premium_narration.json. New held preview attempts one male premade Eleven v3 request only after explicit free/no-overage quota verification on main; no retries, no purchases, no public use of free-tier audio. ASR and independent listening remain required for production. Original chant hash checked; no newly unlicensed soundtrack added. The cancelled prosody workflow 47150554064 is retained manual-only as historical evaluation, no longer an automatic PR gate because the old narration was rejected. Its partial artifact is 15753901177. The replacement held test is intentionally short and tests script structure, male-only selection and quota protection. Existing Sanskrit and audio acceptance gates remain unchanged. No graphics or posting changes.
