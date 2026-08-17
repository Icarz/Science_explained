// src/components/Captions.tsx
// Bold sans-serif caption, bottom-third safe zone, dark semi-opaque pill.
import React from "react";
import { AbsoluteFill } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";

// Without this the headless Chromium used for rendering has no Inter to
// resolve and silently falls back to a generic sans-serif. Narrowed to the
// one weight/subsets actually used below -- the unfiltered loadFont() pulls
// ~126 font files per render and warns about it.
const { fontFamily } = loadFont("normal", {
  weights: ["700"],
  subsets: ["latin", "latin-ext"],
});

export const Captions: React.FC<{ text: string }> = ({ text }) => {
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 160 }}>
      <div
        style={{
          backgroundColor: "rgba(5, 11, 24, 0.75)",
          borderRadius: 24,
          padding: "16px 32px",
          maxWidth: "85%",
          textAlign: "center",
        }}
      >
        <span
          style={{
            fontFamily,
            fontWeight: 700,
            fontSize: 44,
            color: "#ffffff",
          }}
        >
          {text}
        </span>
      </div>
    </AbsoluteFill>
  );
};
