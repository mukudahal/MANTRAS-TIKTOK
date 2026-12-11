# Historical phase 2 fixture — superseded by [current series requirements](SERIES_PRODUCTION.md)

The former three-minute cap and recap pattern below are historical, not production requirements. The current compiler uses five minutes inclusive of fresh openings and endings.

# Phase 2 Nepali screenplay compiler

The evening production input is an **original Nepali retelling** composed from
cited source beats and a separate visual plan. Compiling costs no API calls.
The initial story is Nachiketa and Yama from the Katha Upanishad.

| Episode | Planned duration | Scenes | Shots |
| --- | ---: | ---: | ---: |
| यमको ढोकामा तीन रात | 100 s | 3 | 6 |
| तेस्रो वर र ज्ञानको बाटो | 102 s | 3 plus recap | 6 plus recap |

The word budget estimates 120 spoken words per minute. Actual narration timing
comes from the recorded audio. Sound and action directions are stage directions.

## Compile

```bash
python -m src.story_engine nachiketa
python -m src.story_engine nachiketa --episode 2
python -m src.story_engine nachiketa --episode 2 --narration path/to/episode.wav
```

The compiler emits an ordered outline, Nepali narration and payoff, a cited
recap where appropriate, and contiguous timing for shots and scenes. Each shot
includes framing, camera, action and sound. The media argument probes the audio
stream with FFprobe and rejects audio longer than the selected episode budget.
The shot plan enforces 60–180 seconds. The exported video cap will be validated
during the render and release phases.

## Add a new source and story

1. Identify a verifiable edition and record the source and its license in
   `data/stories/<id>.json`. Compose original Nepali prose only for claims you can
   support. Each beat carries its own source reference, synopsis and narration.
   Leave uncertain assertions out of the curated beats.
2. Add `data/story_plans/<id>.json` with an ordered sequence of episodes and scenes.
   End each episode on a beat that delivers a payoff. Set episode one's recap
   to zero. Further episodes allot 5–15 seconds to recap the previous payoff.
3. Use camera and staging directions for dramatic interpretation. Keep imagined
   visuals out of the narration and use them only to illustrate sourced events.
4. Compile and run the unit tests before opening the PR. The compiler enforces
   source identity, citations, uniqueness and order of beats, and timing.
   Textual faithfulness to the cited source depends on editorial source checking
   when a beat is authored. The template cannot introduce new factual narration.

The pilot uses the 1884 Max Müller edition of the Katha Upanishad as a reference.
The repository carries original Nepali prose and shot directions. It adds no
recordings, model weights, music, generated assets or new runtime dependencies.
