// src/Remake.tsx
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import timing from "../timing.json";
import scriptBlocks from "../script_blocks.json";
import visualMap from "../visual_map.json";
import { Starfield } from "./components/Starfield";
import { WireframeShape } from "./components/WireframeShape";
import { AccentFlow } from "./components/AccentFlow";
import { Captions } from "./components/Captions";

// Stage 6's visual_map.json decides which elements each shot gets. In
// particular the hot-red accent (#ff3b30) is spec-reserved for energy /
// force-flow shots, so it must only render where the mapping asks for it.
const visualMapByBlockId = new Map(visualMap.map((entry) => [entry.block_id, entry]));

export const Remake: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#050b18" }}>
      <Starfield />
      {scriptBlocks.map((block) => {
        const mapping = visualMapByBlockId.get(block.id);
        const elements: string[] = mapping?.elements ?? [];
        return (
          <Sequence
            key={block.id}
            from={(timing.starts as Record<string, number>)[block.id]}
            durationInFrames={(timing.frames as Record<string, number>)[block.id]}
          >
            {elements.includes("wireframe-shape") && <WireframeShape blockId={block.id} />}
            {elements.includes("accent-flow-path") && <AccentFlow blockId={block.id} />}
            {elements.includes("caption") && <Captions text={block.text_en} />}
          </Sequence>
        );
      })}
      <Audio src={staticFile("audio/full_narration.wav")} />
    </AbsoluteFill>
  );
};
