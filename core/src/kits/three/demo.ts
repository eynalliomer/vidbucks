// Demo config: the "glass-product" style spec's palette (core/styles/specs/glass-product.json) on a small product still life.
import type { ThreeStageConfig } from "./ThreeStage";
export const threeDemo: ThreeStageConfig = {
  palette: { bg: "#eceff3", ink: "#0f172a", accent: "#7dd3fc", accent2: "#c4b5fd", highlight: "#ffffff" },
  dark: false, durationSec: 6, fps: 30, width: 1920, height: 1080,
  objects: [
    { kind: "plane", pos: [0, -0.8, 0], size: 14, role: "bg", material: "matte" },
    { kind: "torus", pos: [0, 0.4, 0], size: 1.6, role: "accent", material: "glass", spin: 1.2, enterAt: 0.2 },
    { kind: "sphere", pos: [-1.6, -0.2, 0.6], size: 0.9, role: "accent2", material: "metal", enterAt: 0.5 },
    { kind: "box", pos: [1.7, -0.3, -0.4], size: 0.8, role: "ink", material: "matte", spin: 0.4, enterAt: 0.8 },
  ],
  camera: { radius: 7, height: 2.4, orbitTurns: 0.16 },
  title: { text: "Light through glass", at: 1.4 },
};
