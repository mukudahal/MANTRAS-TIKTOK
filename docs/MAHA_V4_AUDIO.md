# Stage 1 — human Sanskrit chanting, not TTS

The prior 56-second video used **an independent short human reading**
(`Mrityunjaya.ogg` in the legacy GitHub workflow), not the original commercial
YouTube recording. However, no fluent human verified its pronunciation/svara
against the verse, and the recording was unacceptable to the channel owner.
It must not be promoted to future public videos.

New renderer MUST use a different, original or licensed, human-recorded chant:
`assets/chanting/mahamrityunjaya_reviewed.wav`.

Do not regenerate Sanskrit with Sagar, Madhur, ElevenLabs, a clone of the
reference performer, or any other speech synthesizer. Do not slow/stretch
chant audio. Proper Vedic accent/svara must be checked by a knowledgeable human.
The ancient verse itself can be verified at https://vedshala.org/rigveda/7/59/12.

## Review procedure
1. Obtain original / authorized human chant for the **full verse**; keep original
   evidence of permission, attribution and reuse rights for TikTok.
2. Listen carefully to the raw recording without alteration. A qualified
   Sanskrit/Vedic reviewer checks all words and chanting style.
3. Run `sha256sum assets/chanting/mahamrityunjaya_reviewed.wav`.
4. Mark `is_human_recitation`, `words_checked_by_human`,
   `pronunciation_checked_by_human`, `usage_rights_checked`,
   and `recording_listened_to` true only after real review.
5. Record reviewer, date, exact matching SHA256, evidence URL, and 4 cue
   start/end timings in `data/maha_v4_chant_review.json` based on listening
   to this same audio.
6. The source audio hash must always match the approval file. Changing the
   audio invalidates approval.
7. `release_approved_by` and `release_approved_at` are separate final
   human go-live permissions. No automatic TikTok posting is enabled.

If no approved human chant exists, the video generator stops, rather than
substituting slow artificial Sanskrit. This is intentional.
