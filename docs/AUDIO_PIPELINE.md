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
