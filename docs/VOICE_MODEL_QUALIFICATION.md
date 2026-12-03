# Checkpoint 2 — voice model qualification

Research begun December 3, 2026. Status: IN PROGRESS; no production model selected,
no personal audio uploaded, no weights downloaded and no synthesis performed.

| Candidate | Primary evidence | Current decision |
| --- | --- | --- |
| k2-fsa/OmniVoice | [Author model card](https://huggingface.co/k2-fsa/OmniVoice): code Apache-2.0, pretrained weights CC-BY-NC | Excluded from the commercial-compatible production path under the published weights terms. VoiceStudio installation does not change these terms. |
| openarcane/Volt-TTS | [Author model card](https://huggingface.co/openarcane/Volt-TTS): Apache-2.0 stated; owner-reference cloning, Sanskrit and Nepali listed; CUDA GPU with about 8 GB VRAM documented | Candidate for further qualification, not an accepted production engine. Preview release; published eight-language benchmark does not include Sanskrit or Nepali. |
| indra17/swarlekha | [Author model card](https://huggingface.co/indra17/swarlekha): MIT stated; Nepali/English reference-conditioned cloning | Possible Nepali-only candidate; does not establish Sanskrit support. |

Volt's model card also asks users to follow the Rasa, SYSPIN and LibriTTS-R
training-source licenses. [Rasa's dataset card](https://huggingface.co/datasets/ai4bharat/Rasa)
labels its license CC BY 4.0. This is not a completed audit of the dependency,
base-weight, tokenizer or remaining training-source terms. Attempts to read
standalone Volt and base-model LICENSE URLs through web retrieval failed;
model-card labels alone are insufficient to close this checkpoint.

The current workspace exposes about 9.7 GiB RAM and no Docker or nvidia-smi
executable. These checks do not prove that every possible accelerated backend
is unavailable, but no supported CUDA inference environment is established.
A long-running private host and sustainable zero-additional-cost capacity
remain unverified. No claim is made that CPU cloning is impossible; it requires
an actual supported implementation and measured memory/throughput.

## Remaining acceptance evidence

- [ ] Pin candidate model revision and inspect actual weights, tokenizer, codec, base-model and application/dependency license artifacts.
- [ ] Complete the relevant attribution and training-source notices; identify any contradictory restrictions.
- [ ] Verify explicit Sanskrit and Nepali cloning interfaces without built-in narrator substitution.
- [ ] Establish a private supported inference environment with measured memory, storage and synthesis time; no assumption of free perpetual cloud GPU capacity.
- [ ] Prepare separate clean owner reference clips with accurate transcripts.
- [ ] Generate NEW text in both languages and deliver actual private MP3s; installation or replay of the original is not a clone.
- [ ] Independently validate speaker identity, complete words, native Nepali delivery and Sanskrit pronunciation/chant rhythm. Speech language coverage alone does not establish chanting accuracy.

The last three items hand off into checkpoints 3–5; do not mark those complete
when only model research or license qualification is complete.
