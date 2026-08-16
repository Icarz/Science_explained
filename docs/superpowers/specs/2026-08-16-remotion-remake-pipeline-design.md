# Design: Reference-Video Remake Pipeline (Implementation Scaffold)

**Source spec:** `remotion_translate_remake_spec.md` (project root) — this document is the *implementation* design for that spec: what gets built, how the stages are exposed as runnable commands, and the decisions made to fill the gaps the source spec leaves open (tooling availability, execution style, rights-gate enforcement).

**Status:** Approved for implementation planning (2026-08-16).

---

## 1. Environment baseline (verified 2026-08-16)

| Tool | Status |
|---|---|
| ffmpeg 8.1.1 | Installed |
| Node 22.17.0 / npm 10.9.2 | Installed |
| Python 3.12.5 | Installed |
| git | Installed, but this folder is not yet a repo |
| faster-whisper | Not installed — added via `requirements.txt` |
| ElevenLabs / Groq / OpenAI API keys | None set anywhere on this machine — Stage 5 must work without one |

## 2. Scope decisions

- **Build everything now.** All 9 stages of the source spec get a runnable script/command, not just documentation. Stages blocked on missing credentials (Stage 5) get a working, tested placeholder path rather than being skipped.
- **Source video:** no file provided yet. `config/pipeline.config.json` points at a placeholder `source.mp4`; the real file is dropped in before Stage 1 is actually run.
- **Project root:** this folder (`Science_explained/`) becomes the pipeline's project root — the existing spec file stays at the root, everything else builds around it. `git init` here plus a `.gitignore`.
- **Runtime split:** Stages 1–6 are Python scripts (ffmpeg wrapping, local Whisper, JSON transforms — no reason to involve Node). Stages 7–9 are the Node/Remotion project. No unifying wrapper layer — each stage uses whichever runtime fits, invoked directly (`python scripts/stageN_*.py`, `npm run …`).
- **Run style:** one command per stage, run manually in order. No end-to-end orchestrator — this matches the source spec's per-stage acceptance criteria, which require inspecting output before moving on (e.g., diffing STT against burned-in captions at Stage 2, checking translation naturalness at Stage 3).

## 3. Stage-by-stage implementation notes

### Stage 1 — Frame extraction (`scripts/stage1_extract_frames.py`)
Wraps the two ffmpeg invocations from the source spec (fixed-rate sampling + scene-cut detection). Writes `frames/frame_NNN.png` and `frames/scene_cuts.json`. Pure ffmpeg subprocess calls, no new logic beyond argument handling and the scene-cut JSON writer (ffmpeg's scene filter emits to stderr; the script parses that into structured JSON).

### Stage 2 — Transcription (`scripts/stage2_transcribe.py`)
Extracts audio (ffmpeg), then runs local `faster-whisper` (model size `medium`, language hint `fr`). Writes `transcript_fr.json`. Does **not** attempt the burned-in-caption cross-validation automatically (that requires reading the extracted frames, which is a human/vision-review step) — the script prints a reminder and leaves that as a manual acceptance check against Stage 1's frames.

### Stage 3 — Translation (`scripts/stage3_translate_helper.py`)
No translation API call. I (Claude) perform the FR→EN pass inline in conversation when this stage is reached, applying the source spec's rules (naturalness over literalness, preserve technical terms, flag idioms, per-segment word-count ceiling from `duration_s × 2.5 words/sec`). The helper script's job is narrower: given a hand-written `transcript_en.json`, validate every segment against its word-count ceiling (±15%) and report violations. This keeps translation quality a human/LLM judgment call while still giving the pipeline an automated timing-budget check.

### Stage 4 — Script segmentation (`scripts/stage4_segment_script.py`)
Merges `transcript_en.json` with `frames/scene_cuts.json` on a 1:1 basis into `script_blocks.json`. Enforces the 30–60s total-duration target (Shorts range) and errors out (rather than silently truncating) if the script needs cuts, prompting a manual editing pass on `transcript_en.json`.

### Stage 5 — Voiceover (`scripts/stage5_generate_voiceover.py`)
Two modes, selected by flag:
- `--elevenlabs` (default once a key exists): calls ElevenLabs TTS per block, `ffprobe`s each clip for real duration, concatenates with the spec's silence gaps (0.3–0.35s inter-block, 0.4s lead-in, 0.6s tail), and writes `timing.json` from measured durations.
- `--placeholder` (default now, since no key is configured): generates silent clips of each block's *target* duration via ffmpeg (`anullsrc`), runs the same concatenation/timing math. This lets Stages 6–9 be built and tested end-to-end today; swapping to real voiceover later only changes this stage's output, not anything downstream.

Script refuses to run in `--elevenlabs` mode if `ELEVENLABS_API_KEY` isn't set, with a clear setup message.

### Stage 6 — Visual mapping (`scripts/stage6_visual_map_helper.py`)
`visual_map.json` is hand-authored (one entry per frame/shot, informed by looking at the Stage 1 frames) since the design-translation judgment call ("what does this shot look like as flat 2D") isn't automatable. The helper script validates the file's schema against `script_blocks.json` (one mapping per block, no orphans/gaps) rather than generating content.

### Stage 7 — Remotion project build (`src/`)
Standard Remotion project (`Root.tsx`, `Remake.tsx` as the top-level composition driven by `timing.json`, `components/{Starfield,WireframeShape,AccentFlow,Captions}.tsx`). Composition: 1080×1920, 30fps. All animation via `useCurrentFrame()`/`interpolate()`/`spring()` per the source spec's determinism rule. `npm run preview` opens Remotion Studio for iteration.

### Stage 8 — Rights gate (`scripts/stage8_rights_gate.py` + `scripts/checkRightsGate.js`)
- `python scripts/stage8_rights_gate.py --status` — prints current gate state.
- `python scripts/stage8_rights_gate.py --clear "<note explaining the decision>"` — writes `rights_gate.json: {cleared: true, note, timestamp}`.
- `scripts/checkRightsGate.js` reads that file and exits non-zero if `cleared` isn't `true`.
- Wired into `package.json` as `"prerender": "node scripts/checkRightsGate.js"` — npm's lifecycle hook runs it automatically before `"render"` executes, so `npm run render` is physically blocked until the gate is explicitly cleared. This is enforcement, not just a reminder: there's no flag to bypass it from `render` itself (you'd have to run the render command Remotion provides directly, which is a deliberate, visible opt-out rather than an accidental one).

### Stage 9 — Render & QA (`npm run render`)
`remotion render src/index.ts Remake out/final.mp4`, 1080×1920 H.264, audio muxed from `audio/full_narration.wav` (real or placeholder). QA checklist from the source spec stays a manual pass after render (duration, caption legibility, sync, safe-zone, Stage 8 clearance).

## 4. Directory layout

```
Science_explained/                      (project root, git init)
  remotion_translate_remake_spec.md      (existing — source spec)
  docs/superpowers/specs/                (this design doc)
  README.md                              (setup + per-stage usage)
  .gitignore                             (frames/, audio/, out/, node_modules/, __pycache__/, .env, *.wav, *.mp3, *.mp4)
  requirements.txt                       (faster-whisper, ffmpeg-python)
  package.json                           (remotion + deps; prerender/render/preview scripts)
  config/
    pipeline.config.json                 (source video path, fps, language, model size, etc.)
  scripts/
    stage1_extract_frames.py
    stage2_transcribe.py
    stage3_translate_helper.py
    stage4_segment_script.py
    stage5_generate_voiceover.py
    stage6_visual_map_helper.py
    stage8_rights_gate.py
    checkRightsGate.js
    common/
      io_utils.py
      timing_utils.py
      ffmpeg_utils.py
  src/
    Root.tsx
    Remake.tsx
    index.ts
    components/
      Starfield.tsx
      WireframeShape.tsx
      AccentFlow.tsx
      Captions.tsx
  frames/                                (generated, gitignored)
  audio/                                 (generated, gitignored)
  out/                                   (generated, gitignored)
  transcript_fr.json                     (generated, tracked — small JSON)
  transcript_en.json                     (generated, tracked)
  script_blocks.json                     (generated, tracked)
  timing.json                            (generated, tracked)
  visual_map.json                        (generated, tracked)
  rights_gate.json                       (generated, tracked)
```

## 5. Testing approach

- Stages 1, 2, 4, 5 (`--placeholder`), 8 are fully exercisable today without any external file or key, using a short synthetically-generated test clip (ffmpeg `testsrc`/`sine` source) — this validates the plumbing before the real reference video is dropped in.
- Stage 6/7/9 get exercised with the placeholder-audio path plus hand-written minimal `visual_map.json`/frames so the Remotion composition and render can be verified end-to-end.
- Real quality acceptance (caption accuracy, translation naturalness, visual fidelity) only means anything once the real source video is supplied — that's a manual pass at that time, not something the implementation plan can test for.

## 6. Out of scope (unchanged from source spec)

True 3D reproduction; the publishing decision itself (Stage 8 is a gate, not a resolver — the *decision* is still yours to make and record in the `--clear` note).
