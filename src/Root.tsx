import React from "react";
import { Composition } from "remotion";
import { Remake } from "./Remake";
import timing from "../timing.json";

export const Root: React.FC = () => {
  return (
    <Composition
      id="Remake"
      component={Remake}
      durationInFrames={timing.total_frames}
      fps={timing.fps}
      width={1080}
      height={1920}
    />
  );
};
