// src/components/Starfield.tsx
// Dark navy background, animated star-dot field, slow parallax drift.
// Uses Remotion's seeded random() (deterministic per the render-determinism
// rule), never Math.random().
import React from "react";
import { AbsoluteFill, random, useCurrentFrame } from "remotion";

const STAR_COUNT = 80;

export const Starfield: React.FC = () => {
  const frame = useCurrentFrame();

  const stars = new Array(STAR_COUNT).fill(0).map((_, i) => {
    const seedX = random(`star-x-${i}`);
    const seedY = random(`star-y-${i}`);
    const speed = 0.02 + random(`star-speed-${i}`) * 0.03;
    const y = (seedY * 100 + frame * speed) % 100;
    return { x: seedX * 100, y };
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#050b18" }}>
      <svg width="100%" height="100%" style={{ position: "absolute" }}>
        {stars.map((s, i) => (
          <circle key={i} cx={`${s.x}%`} cy={`${s.y}%`} r={1.2} fill="#ffffff" opacity={0.6} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
