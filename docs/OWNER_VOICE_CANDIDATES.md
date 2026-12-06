# Checkpoint 4 — owner voice profiles and MP3s

**IN PROGRESS; candidate profiles are inactive and production remains HELD.**

The owner supplied both original recordings and consented to voice cloning.
Checkpoint 3 qualifies the managed cloud runtime and recoverable private state;
it does not approve any voice output. No paid provider, generic voice fallback,
personal-device processing or publication is enabled here.

## Prepared references

The Sanskrit candidate uses 12.04 seconds between quiet regions; the Nepali
candidate uses 12.10 seconds. Processing is mono 24 kHz PCM, pause boundaries
and bounded gain only (approximately +1.36 dB Sanskrit and +3.25 dB Nepali).
There is no speech-rate change or automatic denoising that could damage vowels.
Quiet boundaries are acoustic heuristics, not proof of complete words or exact
transcripts. References, source hashes, profiles and embeddings remain private.

The logical identifiers `MANTRAS_SANSKRIT_MASTER` and `MANTRAS_NEPALI_MASTER`
have versioned candidate records with `candidate_not_activated` status. They
must not be described as validated masters. Missing exact reference transcripts
remain explicit null values. Reference-embedding-only generation does not
pretend to provide transcript-conditioned cloning or verified chanting prosody.

The generation script verifies each private reference against its profile and
checks the pinned model revision. It creates reusable private speaker-embedding
files without pickle, generates owner-conditioned audio and encodes actual MP3s.
Output status is always HELD; changing a candidate to release-approved makes
this script reject it rather than accepting an unauthorized configuration.

## Run privately

In the verified Linux environment, from the repository:

```bash
python -m src.owner_voice_candidates --root /private/path/candidates \
  --language sanskrit --original /private/path/owner-sanskrit.mp3
python -m src.owner_voice_candidates --root /private/path/candidates \
  --language nepali --original /private/path/owner-nepali.mp3
python -m scripts.generate_owner_voice_candidates \
  --root /private/path/candidates --model-root /private/path/verified-runtime
```

Keep originals and references outside Git with mode 0600 and private directories
0700. The candidate profiles record private original/reference hashes; never
copy those profiles into public artifacts. The script refuses overwrites of
previous candidates, so a failed job requires inspecting its private outputs
before another attempt. Never blindly rerun an uncertain generation job.

The requested Sanskrit text is the catalog's verified Bhagavad Gita 2.64.
The Nepali sample contains the existing context, meaning and distinct original
reflection. The evening sample is an excerpt of the existing source-backed
Nachiketa retelling, not a complete evening episode or an approved final script.
These samples are voice evaluation material, not finished video audio.

## Remaining before checkpoint 4 is complete

- [ ] Pair each selected owner reference with an exact, verified transcript.
- [ ] Verify requested-text coverage in every generated sample; elapsed audio
  length does not prove complete speech or correct pronunciation.
- [ ] Produce complete evening narration in addition to the excerpt.
- [ ] Preserve private source-to-output comparison evidence and all candidates.
- [ ] Keep profiles inactive until checkpoint 5 calibrates automatic identity,
  Sanskrit/Nepali pronunciation, accent, rhythm and naturalness acceptance.

Checkpoint 5 remains the next checkpoint after this work. Uncalibrated ASR or a
speaker similarity score alone must never activate a master or resume publishing.


## Complete episode evaluation (held)

The separate full-episode entry point compiles the existing cited screenplay
rather than taking only its first beat. For Nachiketa episode 1 it requests
all three scenes (36, 28 and 36 seconds); episode 2 includes its seven-second
recap and all three remaining scenes. The voice runtime remains the pinned
private owner-conditioned model, with no generic fallback or new provider.

Run only in the qualified private cloud environment with the restored
reference/profile and verified model snapshot:

```bash
python -m scripts.generate_held_owner_episode \
  --root /private/path/candidates --model-root /private/path/verified-runtime \
  --episode 1
```

The script creates a new private episode directory and refuses to overwrite
it. It preserves the cited scene text, rejects silent/nonfinite/clipped or
over-budget waveforms, concatenates the speech in source order without
retiming or truncation, and measures the final WAV/MP3 against the episode
budget. The report records measured sample boundaries and file hashes, not
verified spoken-word timestamps. Those boundaries are contiguous narration
positions, not the planned animation timeline. A failed attempt leaves its
private directory for inspection; no automatic retry or publish is performed.

This path still uses embedding-only conditioning. Exact owner reference
transcripts, independent pronunciation, identity, naturalness and actual
spoken coverage remain unverified. No full-episode generation result is
asserted by the implementation or its synthetic regression tests. Do not
activate either master or advance the production acceptance gate solely
because the software checks pass.


## Private reference transcription and conditioning comparison (held)

The next checkpoint 4 tool recognizes each exact private candidate WAV using
the pinned Sanskrit Su-śrotā model or the pinned NepTrans and Whisper-medium
Nepali models. Public model assets are resolved before private inference;
recognition uses local snapshots and the existing Python socket guard.
This is not OS network isolation. The tool records reference and model hashes,
raw hypotheses and provisional confidence evidence inside a new private
directory. Nepali requires exact NFC/whitespace agreement between the two
recognizers and provisional confidence checks. Sanskrit has only one
recognizer in this trial. Neither agreement nor a single hypothesis establishes
an exact reference transcript, chanting or naturalness. Previous human-control
calibration showed substantial recognizer error.

On the qualified private cloud worker, install the existing screened ASR
dependencies if absent (onnxruntime 1.23.2 and faster-whisper 1.2.1; check
compatibility with the private runtime lock before running). Use separate
language invocations:

```bash
python -m scripts.prepare_held_reference_transcripts \
  --root /private/path/candidates --language sanskrit \
  --model-root /private/path/verified-runtime
python -m scripts.prepare_held_reference_transcripts \
  --root /private/path/candidates --language nepali \
  --model-root /private/path/verified-runtime
```

Omit --model-root to run recognition only. With that argument, a usable
tentative hypothesis triggers a same-text, same-reference, same-seed
embedding-only versus transcript-conditioned comparison. Both outputs remain
HELD. Missing or disagreeing hypotheses stop comparison; no invented
reference text or generic voice is substituted. New files are private; an
existing output directory is never overwritten. Inspect a partial attempt
before any retry. No public runner, profile activation, publishing or spending
is authorized by this code. Real recognition and synthesis have not yet been
executed for these owner clips by this change. Validate with calibrated
independent evidence before marking the checkpoint complete.
