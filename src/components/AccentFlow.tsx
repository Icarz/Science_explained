// src/components/AccentFlow.tsx
// Hot red accent for energy/force-flow elements only -- never structural lines.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

const DASH_LENGTH = 600;

export const AccentFlow: React.FC<{ blockId: string }> = ({ blockId }) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [10, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <svg width="100%" height="100%" viewBox="0 0 1080 1920">
        <path
          d="M 340 960 L 740 960"
          stroke="#ff3b30"
          strokeWidth={2}
          fill="none"
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
          data-block={blockId}
        />
      </svg>
    </AbsoluteFill>
  );
};
