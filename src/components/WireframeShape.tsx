// src/components/WireframeShape.tsx
// Glowing cyan-blue SVG stroke with a stroke-dasharray draw-on reveal.
// The actual per-shot geometry is a Stage 6 design decision (visual_map.json);
// this renders a generic placeholder line until real per-block paths are
// authored -- swap the `d` attribute per block_id when doing that pass.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

const DASH_LENGTH = 1000;

export const WireframeShape: React.FC<{ blockId: string }> = ({ blockId }) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <svg width="100%" height="100%" viewBox="0 0 1080 1920">
        <defs>
          <filter id={`glow-${blockId}`}>
            <feGaussianBlur stdDeviation="4" result="blur" />
          </filter>
        </defs>
        <path
          d="M 200 900 L 880 900"
          stroke="#4fc3f7"
          strokeWidth={4}
          fill="none"
          opacity={0.6}
          filter={`url(#glow-${blockId})`}
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
        />
        <path
          d="M 200 900 L 880 900"
          stroke="#4fc3f7"
          strokeWidth={1.5}
          fill="none"
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
        />
      </svg>
    </AbsoluteFill>
  );
};
