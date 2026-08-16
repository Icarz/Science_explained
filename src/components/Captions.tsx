// src/components/Captions.tsx
// Bold sans-serif caption, bottom-third safe zone, dark semi-opaque pill.
import React from "react";
import { AbsoluteFill } from "remotion";

export const Captions: React.FC<{ text: string }> = ({ text }) => {
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 160 }}>
      <div
        style={{
          backgroundColor: "rgba(5, 11, 24, 0.75)",
          borderRadius: 24,
          padding: "16px 32px",
          maxWidth: "85%",
        }}
      >
        <span
          style={{
            fontFamily: "Inter, sans-serif",
            fontWeight: 700,
            fontSize: 44,
            color: "#ffffff",
            textAlign: "center",
          }}
        >
          {text}
        </span>
      </div>
    </AbsoluteFill>
  );
};
