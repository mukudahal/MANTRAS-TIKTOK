# Locked cinematic visual direction — v1

Status: owner-approved visual direction, 2026-12-02. This is a binding design requirement for Phase 4 and all later production. It is not a claim that the renderer has already achieved the target. Change style only with explicit owner approval. New stories must remain original, not repeat earlier shots or videos.

## Approved visual reference families
The owner approved the four visual families presented in the preceding design discussion:
1. Shiva at Mount Kailash: cinematic devotional atmosphere, detailed sacred iconography, mountain scale, volumetric light and mist.
2. Krishna and Arjuna at the chariot: richly detailed traditional clothing, expressive consistent 3D characters, genuine rigged body movement and cinematic staging.
3. Ancient Hindu temple: realistic stone, warm golden sunlight, deep spatial perspective, atmospheric detail.
4. Sage in a forest ashram: mythological storytelling with natural environmental movement, warm film lighting and expressive characters.

These are written reference descriptions; the exact previously displayed search images were not supplied as downloadable source assets. Do not claim pixel-identical reproduction or reuse third-party imagery without rights clearance. Build original reference sheets, character turnarounds and representative rendered keyframes in Phase 4, record their hashes and rights, then require a visual comparison with those anchors for every new character and shot.

## Non-negotiable design and animation
- Unified cinematic, detailed, stylized-realistic 3D film aesthetic. No flat slideshow, basic pan/zoom on stills, low-detail substitute, random style drift or photoreal impersonation.
- Lock character identity through rig, face, proportions, costume palette, sacred attributes and culturally appropriate iconography; changes in clothing or age must be story-justified and recorded.
- Genuine articulated character movement: walking, gestures, gaze, facial acting where relevant; moving cloth, foliage, water, flame, particles and lighting where appropriate. Camera motion alone is not character animation.
- Physically plausible staging, coherent scale, spatial continuity, motivated camera and lens choice, restrained cuts, cinematic lighting and color grading.
- Use warm gold/amber for devotional light, natural forest/earth colors, cool mountain blues and neutral shadows when motivated by setting. Preserve readable contrast, natural skin and costume materials. Do not invent sacred symbols or alter scripture to match visuals.
- Output 1080x1920 vertical, 30 fps, no narration subtitles, caption panels, or footer text. Any separately approved scripture title or verse typography must use readable Devanagari shaping and remain in safe areas; narration synchronized to verified audio. Avoid flicker, morphing, identity drift, watermarks, broken limbs, unreadable typography and clipping.
- Preferred production stack: Blender (headless bpy), Rigify, MPFB/MakeHuman where compatible, licensed motion capture, Geometry Nodes, appropriately licensed Poly Haven textures/HDRIs, Remotion and FFmpeg. Benchmark Eevee/Cycles settings before choosing. Optimize geometry and render chunks without compromising the approved aesthetic.
- Paid or credit-limited generation tools are optional evaluation only unless zero-charge automation and commercial output rights are verified. No purchases, public release or rights bypass.
- Phase 4 acceptance: original reference assets, character bible and shot continuity checks; real motion evidence (bone/object animation and sampled frame differences, not camera-only); representative mantra, story and 180-second story benchmarks; visual review against reference families; record render time, hardware, resolution and license manifests. Reject substandard output rather than silently fallback to stills.
- Existing Phase 3 human pronunciation and listening gates remain intact; this design lock does not start Phase 4 implementation or change the 05:00 and 18:00 Nepal schedule.

## YouTube Agent Skill assessment
Reviewed upstream https://github.com/Jakeschincariol/chatgpt-youtube-agent-skill at commit `6314d3c17dfa1e596096654204e8a09e28cdfd74`. MIT, copyright 2026 Jake Schincariol. Eleven skills and six dependency-free Python scripts. No renderer, uploader or AI media generator. Treat as an optional source of methodology, not an installed production dependency. Potential Phase 6 uses: honest Nepali/English title-thumbnail pairing, search metadata, original story hooks, audience-retention analytics and public channel-relative trend analysis. The existing 2 daily video schedule, scripture fidelity, visual lock, no duplicate content and no publishing without approval supersede upstream generic advice. English-only ASCII tokenization in hookscore/title and dead-air restart detection requires Unicode-aware Nepali tests before integration. Never automatically cut intentional Sanskrit chanting or devotional silence. Upstream retention scores and title heuristics are advisory, not proof of virality. If vendoring code later, pin the reviewed revision, retain MIT license, review all scripts, test and do not introduce automatic account writes.

## Owner correction — December 8, 2026
The supplied 44.37-second Gayatri sample is rejected. Preserve the historical file only as audit evidence, never as a production fallback. Restore the approved elder sage character reference, with consistent identity, costume and articulated motion. Original exact reference assets are still required; do not substitute landscape photography or invent an approved asset. See `data/gayatri_rebuild_plan.json` for a held screenplay. All production holds remain in force.
