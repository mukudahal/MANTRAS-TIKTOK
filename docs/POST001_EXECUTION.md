# Post #001 — remaining production execution

The owner supplied new Sanskrit and Nepali reference recordings on December 8.
English is reserved for a separate future project and is excluded here.
Owner's latest instructions permit existing matched recordings, validated private cloning and zero-cost fallback. Edge Sagar is a Nepali candidate, not an owner clone. Sanskrit still requires source-matched speech and pronunciation validation.
Keep all recordings, reference profiles, embeddings, model state and held outputs
outside Git, on a private worker. No public CI audio artifacts.

The new recordings were technically inspected and private candidate references
prepared; this does not certify the spoken transcript, identity or pronunciation.
The current local runtime does not have the qualified model installed and cannot
resolve its model download host. No fresh synthesis or final MP4 is asserted.

## Run on the qualified private worker

1. Restore/install the pinned model according to PRIVATE_VOICE_INFRASTRUCTURE.md.
   Prepare or restore the latest two private references using the existing
   owner_voice_candidates tool. Do not overwrite previous candidates.
2. Run:

   `python -m scripts.generate_post001_audio --root /private/candidates --model-root /private/model-runtime`

   The exact source verse, Nepali meaning and reflection are generated in three
   private segments, without any English or generic fallback. Review the full
   spoken text, pronunciation, naturalness and speaker identity independently.
   The generated report stays HELD.
3. Produce original cinematic 3D animated shots matching VISUAL_STYLE_LOCK.md:
   sage at dawn, source-appropriate Savitr symbolism, expressive explanation,
   closing devotional reflection. AI-created concept art must not be mistaken
   for animated footage. Render native vertical 2160x3840 at 30fps; align the
   complete visual duration to accepted audio, without truncating the chant.
4. Assemble the full video:

   `python -m src.cinematic_assembly --visual /private/animation.mp4 --audio /private/candidates/held-output/post001-gayatri-v1/mastered.wav --output /private/post001.mp4 --slot morning`

   This is the complete mux/encode path, not a renderer. It rejects wrong
   dimensions, FPS, extra streams, duration limits or >1 frame mismatch.
   It cannot detect burned-in text or certify real character motion; review
   sampled frames and actual motion, as well as the final mastered soundtrack.
5. Keep the release hold until the full MP4 passes review and Buffer delivery,
   destination, durable numbering and duplicate checks are verified. Do not
   resume the retired slideshow or direct platform routes.

No new spending, no published posts, no changes to unrelated repositories.

## Actual Edge candidate execution
The read-only Post 001 actual Edge Nepali synthesis workflow runs the actual source-specific narration on a public standard GitHub runner with three bounded retries. Only technical report metadata is retained; no private reference recording is transferred. No release verdict is implied by a successful synthesis. The Edge service requires network connectivity and permitted public usage must be established; it does not provide a Sanskrit chant verification guarantee.
