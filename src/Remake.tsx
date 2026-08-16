// src/Remake.tsx
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import timing from "../timing.json";
import scriptBlocks from "../script_blocks.json";
import { Starfield } from "./components/Starfield";
import { WireframeShape } from "./components/WireframeShape";
import { AccentFlow } from "./components/AccentFlow";
import { Captions } from "./components/Captions";

export const Remake: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#050b18" }}>
      <Starfield />
      {scriptBlocks.map((block) => (
        <Sequence
          key={block.id}
          from={(timing.starts as Record<string, number>)[block.id]}
          durationInFrames={(timing.frames as Record<string, number>)[block.id]}
        >
          <WireframeShape blockId={block.id} />
          <AccentFlow blockId={block.id} />
          <Captions text={block.text_en} />
        </Sequence>
      ))}
      <Audio src={staticFile("audio/full_narration.wav")} />
    </AbsoluteFill>
  );
};
