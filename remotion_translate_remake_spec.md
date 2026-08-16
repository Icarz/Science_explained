# Spec: Reference-Video Analysis → Flat 2D Remotion Remake

**Status note before anything else:** this spec documents the full pipeline you asked for — frame extraction, transcription, translation, flat 2D generation. It does not resolve the open question from the last message: publishing a translated, frame-mapped remake of another creator's video is a rights question, not a technical one. Stage 8 below is a hard gate on that — treat everything before it as safe to run for internal reference/style-study, and treat Stage 8 as the point where you decide whether the output ships as-is, gets rewritten with original wording, or stays an internal reference only.

---

## 0. Goal & Scope

Take a source reference video (landscape, French narration, hologram-wireframe visual style) and produce a finished English, flat/2D, vertical (9:16) Remotion video that follows the same scene structure and pacing, using open/self-generated assets only (no 3D models, no proprietary footage).

**In scope:** frame extraction, transcription, translation, script segmentation, TTS voiceover, flat SVG visual mapping, Remotion build, render, QA.

**Out of scope:** true 3D reproduction (separate spec if pursued later), publishing decision (Stage 8 gate).

---

## 1. Stage 1 — Frame Extraction

| Item | Spec |
|---|---|
| Tool | `ffmpeg` |
| Command pattern | `ffmpeg -i source.mp4 -vf "fps=1" frames/frame_%03d.png` |
| Sampling rate | 1 fps for a full shot inventory; add scene-cut detection (`ffmpeg -vf "select='gt(scene,0.4)'"`) to catch hard cuts missed by fixed sampling |
| Output | `frames/frame_NNN.png`, plus `frames/scene_cuts.json` listing timestamp + frame number of each detected cut |
| Acceptance | Every distinct camera setup in the source has at least one representative frame captured |

## 2. Stage 2 — Audio Extraction & Transcription

| Item | Spec |
|---|---|
| Audio extraction | `ffmpeg -i source.mp4 -vn -acodec pcm_s16le -ar 44100 audio.wav` |
| Transcription tool | Whisper-family STT (e.g. `faster-whisper`, model size `medium` or better), language hint `fr` |
| Cross-validation | Diff STT output against the burned-in on-screen captions (already visible in the source frames) — burned captions are ground truth where they disagree with STT |
| Output | `transcript_fr.json`: array of `{start_s, end_s, text}` segments, one per caption/narration beat |
| Acceptance | Every segment's text matches the burned-in caption for that timestamp; no segment gaps longer than 1.5s unexplained by a visual-only beat |

## 3. Stage 3 — Translation (FR → EN)

| Item | Spec |
|---|---|
| Method | LLM-based translation pass, not literal word-for-word — optimize for spoken naturalness and pacing parity, not transcript fidelity |
| Constraints | Preserve technical accuracy of physics/engineering terms (e.g. "compresseur," "arbre du réacteur"); flag any idiom that doesn't have a direct English equivalent for manual review |
| Length control | English tends to run 10-20% longer than French for equivalent meaning — each translated segment gets a target word-count ceiling derived from its original segment's duration × speaking rate (≈2.5 words/sec) so it doesn't blow the timing budget |
| Output | `transcript_en.json`: same shape as Stage 2, plus `target_duration_s` per segment |
| Acceptance | Every segment fits its timing budget within ±15% without sounding rushed when read aloud |

## 4. Stage 4 — Script Segmentation

| Item | Spec |
|---|---|
| Rule | One segment = one Remotion `<Sequence>` = one visual beat. Segments map 1:1 to Stage 1's scene-cut list. |
| Total duration target | 30–60s (Shorts range) — if the full translated/segmented script exceeds this, cut segments rather than compress narration speed |
| Output | `script_blocks.json`: ordered list of `{id, text_en, visual_ref_frame, target_duration_s}` |

## 5. Stage 5 — Voiceover Generation

| Item | Spec |
|---|---|
| Tool | ElevenLabs API, Starter plan ($6/mo, 30k credits ≈ 30 min/month, commercial license included) |
| Voice | One consistent voice locked for the whole video; note style/stability settings used so future videos match |
| Per-block output | `audio/block_NN.mp3` |
| Measurement | `ffprobe` each generated clip for actual duration — **do not trust the target from Stage 4**, the real clip duration is what drives the timeline |
| Assembly | Concatenate with fixed silence gaps (recommend 0.3–0.35s between blocks, 0.4s lead-in, 0.6s tail) into `audio/full_narration.wav` |
| Output | `timing.json`: `{frames: {...}, starts: {...}, total_frames, fps}` — exact frame boundaries computed from measured durations, same structure used in the earlier physics-short test |

## 6. Stage 6 — Frame-to-Flat-Visual Mapping

For each reference frame/shot from Stage 1, define its flat 2D equivalent. This is the design translation layer — it does not touch 3D geometry, only 2D composition that reads as "same family."

| Design token | Value |
|---|---|
| Background | Dark navy (`#050b18`–`#0a1428`), animated star-dot field, slow parallax drift |
| Primary line color | Glowing cyan-blue (`#4fc3f7` core, blurred glow layer behind at ~60% opacity) |
| Accent color | Hot red (`#ff3b30`) for energy/force-flow elements only — never used for structural lines |
| Line treatment | SVG stroke, 1.5–2px, `stroke-dasharray` draw-on reveal synced to voiceover entry, `feGaussianBlur` glow duplicate underneath |
| Typography (captions) | Bold sans-serif (e.g. Inter/Poppins Bold), white fill, dark semi-opaque pill or outline behind, bottom-third safe zone |
| Per-shot mapping | `visual_map.json`: `{frame_ref, subject (e.g. "turbine-cutaway"), composition_notes, elements: [background, wireframe-shape, accent-flow-path, caption]}` |

## 7. Stage 7 — Remotion Project Build

| Item | Spec |
|---|---|
| Structure | `src/Root.tsx` (registers composition), `src/PhysicsShort.tsx` (top-level Sequence layout driven by `timing.json`), `src/components/{Starfield,WireframeShape,AccentFlow,Captions}.tsx` |
| Composition | 1080×1920, 30fps, duration = `timing.json.total_frames` |
| Sequencing | One `<Sequence from={starts[block]} durationInFrames={frames[block]}>` per script block, rendering that block's mapped visual + caption + its audio slice |
| Audio | `<Audio src="full_narration.wav">` at the composition root, not per-block, to avoid resync drift |
| Determinism rule | All animation driven by `useCurrentFrame()` / `interpolate()` / `spring()` — no real-time or random values, per Remotion's render-determinism requirement |

## 8. Stage 8 — Rights/Compliance Gate ⛔

**This is a decision point, not a technical step.** Before rendering final output for publish:

- If the final English script is a close translation of the source creator's original wording → treat as a derivative work. Do not publish without either (a) confirmed permission/license from the source creator, or (b) rewriting the script in your own words while keeping only the underlying (non-copyrightable) facts and general structure.
- If the shot composition (Stage 6 mapping) closely mirrors the source's specific camera framing/sequence choices beat-for-beat → same consideration applies to visual structure, separate from the wording question.
- Recommended default: use this pipeline's output as an internal style/pacing reference, and swap in the original English script (the "planes don't fly the way you think" version) before anything goes out publicly.

## 9. Stage 9 — Render & QA

| Item | Spec |
|---|---|
| Render command | `npx remotion render src/index.ts PhysicsShort out/final.mp4` |
| Output spec | 1080×1920, H.264, audio muxed from `full_narration.wav` |
| QA checklist | (1) total duration within 30–60s target, (2) captions legible at mobile thumbnail size, (3) audio/caption sync within 1 frame, (4) no visual element cut off in the 9:16 safe zone, (5) Stage 8 gate explicitly cleared |

---

## Tooling Summary

| Purpose | Tool | Cost |
|---|---|---|
| Frame/audio extraction | ffmpeg | Free |
| Transcription | faster-whisper (local) | Free |
| Translation | LLM pass | Included in this session |
| Voiceover | ElevenLabs Starter | $6/mo (~30 min audio) |
| Video generation | Remotion (individual/commercial use) | Free under current license |
| Rendering | Remotion CLI + ffmpeg | Free |

## Directory Convention

```
project/
  frames/               (Stage 1)
  audio.wav             (Stage 2 input)
  transcript_fr.json     (Stage 2 output)
  transcript_en.json     (Stage 3 output)
  script_blocks.json     (Stage 4 output)
  audio/block_NN.mp3     (Stage 5)
  audio/full_narration.wav
  timing.json             (Stage 5)
  visual_map.json         (Stage 6)
  src/                    (Stage 7 — Remotion project)
  out/final.mp4           (Stage 9)
```
