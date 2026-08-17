# Reference-Video Remake Pipeline

Runnable implementation of `remotion_translate_remake_spec.md` — see that
file for the full stage-by-stage spec, and
`docs/superpowers/specs/2026-08-16-remotion-remake-pipeline-design.md` for
the implementation decisions behind this scaffold.

## Setup

    pip install -r requirements.txt
    npm install

## Running the pipeline

Run one stage at a time and inspect the output before moving to the next —
several stages have manual acceptance checks (see the spec) that nothing
here automates.

1. **Frame extraction**
   `python scripts/stage1_extract_frames.py --input source.mp4`
   → `frames/frame_NNN.png`, `frames/scene_cuts.json`

2. **Transcription**
   `python scripts/stage2_transcribe.py --input source.mp4`
   → `transcript_fr.json`. Manually cross-check against burned-in captions
   visible in `frames/`.

3. **Translation**
   Ask Claude to translate `transcript_fr.json` into `transcript_en.json`
   (adds `target_duration_s` per segment). Then validate the timing budget:
   `python scripts/stage3_translate_helper.py --transcript transcript_en.json`

4. **Script segmentation**
   `python scripts/stage4_segment_script.py --transcript transcript_en.json --scene-cuts frames/scene_cuts.json`
   → `script_blocks.json`. Errors out if total duration is outside 30–60s.

5. **Voiceover**
   `python scripts/stage5_generate_voiceover.py --script-blocks script_blocks.json --mode placeholder`
   → `public/audio/full_narration.wav`, `timing.json`. Use `--mode elevenlabs`
   once `ELEVENLABS_API_KEY` is set.

6. **Visual mapping**
   Hand-author `visual_map.json` (one entry per block, informed by the
   Stage 1 frames), then validate:
   `python scripts/stage6_visual_map_helper.py --visual-map visual_map.json --script-blocks script_blocks.json`

7. **Remotion build / preview**
   `npm run preview` — opens Remotion Studio for iterating on `src/`.
   Note: `npm run preview`/`npm run render` need `public/audio/full_narration.wav`
   to exist first — run Stage 5 (even in `--placeholder` mode) before previewing
   on a fresh clone, since `public/audio/` is gitignored and ships no fixture.

8. **Rights gate**
   `python scripts/stage8_rights_gate.py --status`
   `python scripts/stage8_rights_gate.py --clear "<reason for the decision>"`
   `npm run render` refuses to run until this is cleared.
   Note: the gate only guards `npm run render`. `npm run render --ignore-scripts`
   skips the `prerender` hook entirely, and Remotion Studio's own Render button
   (via `npm run preview`) never goes through it either — treat Studio-rendered
   output as unreviewed for the rights gate's purposes.

9. **Render**
   `npm run render` → `out/final.mp4`. Manual QA checklist in the spec:
   duration, caption legibility, audio/caption sync, safe-zone, rights
   clearance.

## Directory convention

    source.mp4              (you provide this)
    frames/                 (Stage 1, gitignored)
    transcript_fr.json      (Stage 2)
    transcript_en.json      (Stage 3, hand-authored with Claude)
    script_blocks.json      (Stage 4)
    public/audio/           (Stage 5, gitignored)
    timing.json             (Stage 5)
    visual_map.json         (Stage 6, hand-authored)
    src/                    (Stage 7 — Remotion project)
    rights_gate.json        (Stage 8, tracked — records the actual clearance decision)
    out/final.mp4           (Stage 9, gitignored)
