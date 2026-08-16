// src/components/WireframeShape.tsx
// Glowing cyan-blue SVG stroke with a stroke-dasharray draw-on reveal.
// The actual per-shot geometry is a Stage 6 design decision (visual_map.json);
// this renders a generic placeholder line until real per-block paths are
// authored -- swap the `d` attribute per block_id when doing that pass.
//
// The glow filter uses filterUnits="userSpaceOnUse" with an absolute region
// covering the full composition canvas (plus margin). This is deliberate:
// under the default objectBoundingBox units, percentage-based x/y/width/height
// are still fractions of the *path's own geometry bounding box* -- for a
// perfectly horizontal (or vertical) line that bounding box has zero height
// (or width), so any percentage of it is still zero and the filter region
// collapses, silently dropping the feGaussianBlur output. userSpaceOnUse with
// absolute coordinates sidesteps that entirely, so the glow renders correctly
// regardless of the path's orientation.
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
          <filter
            id={`glow-${blockId}`}
            filterUnits="userSpaceOnUse"
            x={-200}
            y={-200}
            width={1480}
            height={2320}
          >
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
