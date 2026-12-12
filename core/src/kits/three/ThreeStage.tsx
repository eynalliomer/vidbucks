// KIT "ThreeStage": a three.js scene driven by a Vidbucks style spec (core/styles/specs/<id>.json, `three: true` styles:
// glass-product, lowpoly-island, white-model, memphis-diorama, hologram-hud, lidar-survey ...). The config names objects
// (box, sphere, torus, cone, cylinder, ico = low-poly, plane), their palette ROLE (bg | ink | accent | accent2 | highlight)
// and material (matte | glass | metal | glow | flat | wire), plus an orbit camera. Everything is a pure function of the
// frame, so renders are deterministic. Built on three.js (MIT, three.js authors) via @remotion/three + @react-three/fiber.
// Render with WebGL: npx remotion render src/index.ts Tpl-ThreeStage out/x.mp4 --gl=angle (or --gl=swangle without a GPU).
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { loadFont } from "@remotion/google-fonts/InterTight";
import { EASE, clamp } from "../motion";

const { fontFamily: SANS } = loadFont("normal", { weights: ["700"], subsets: ["latin", "latin-ext"] });

export type Role = "bg" | "ink" | "accent" | "accent2" | "highlight";
export type Palette = Record<Role, string>;
export type ThreeObject = {
  kind: "box" | "sphere" | "torus" | "cone" | "cylinder" | "ico" | "plane";
  pos: [number, number, number]; size?: number; role?: Role; material?: "matte" | "glass" | "metal" | "glow" | "flat" | "wire";
  spin?: number;              // turns per 10 s around y
  enterAt?: number;           // seconds: rises into place with an ease-out
};
export type ThreeStageConfig = {
  palette: Palette; dark?: boolean; durationSec: number; fps: number; width: number; height: number;
  objects: ThreeObject[];
  camera?: { radius?: number; height?: number; orbitTurns?: number; startAngle?: number; fov?: number };
  title?: { text: string; at?: number; until?: number };
};

const Mat: React.FC<{ o: ThreeObject; p: Palette }> = ({ o, p }) => {
  const color = p[o.role ?? "accent"];
  switch (o.material ?? "matte") {
    case "glass": return <meshPhysicalMaterial color={color} transmission={0.9} roughness={0.08} thickness={0.6} ior={1.4} />;
    case "metal": return <meshStandardMaterial color={color} metalness={0.9} roughness={0.25} />;
    case "glow": return <meshStandardMaterial color={color} emissive={color} emissiveIntensity={1.6} />;
    case "flat": return <meshLambertMaterial color={color} flatShading />;
    case "wire": return <meshBasicMaterial color={color} wireframe />;
    default: return <meshStandardMaterial color={color} roughness={0.7} />;
  }
};

const Geo: React.FC<{ o: ThreeObject }> = ({ o }) => {
  const s = o.size ?? 1;
  switch (o.kind) {
    case "box": return <boxGeometry args={[s, s, s]} />;
    case "sphere": return <sphereGeometry args={[s * 0.6, 48, 48]} />;
    case "torus": return <torusGeometry args={[s * 0.55, s * 0.18, 32, 96]} />;
    case "cone": return <coneGeometry args={[s * 0.55, s, 40]} />;
    case "cylinder": return <cylinderGeometry args={[s * 0.45, s * 0.45, s, 40]} />;
    case "ico": return <icosahedronGeometry args={[s * 0.65, 0]} />;
    case "plane": return <planeGeometry args={[s, s]} />;
  }
};

export const ThreeStage: React.FC<{ cfg: ThreeStageConfig }> = ({ cfg }) => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const t = frame / fps, u = frame / durationInFrames;
  const cam = { radius: 7, height: 2.2, orbitTurns: 0.18, startAngle: -0.4, fov: 35, ...cfg.camera };
  const ang = cam.startAngle + EASE.inOut(u) * cam.orbitTurns * Math.PI * 2;
  const p = cfg.palette;
  const titleK = cfg.title ? clamp((t - (cfg.title.at ?? 0.6)) / 0.6) * (1 - clamp((t - (cfg.title.until ?? cfg.durationSec - 0.8)) / 0.4)) : 0;
  return (
    <AbsoluteFill style={{ background: p.bg }}>
      <ThreeCanvas width={width} height={height} camera={{ fov: cam.fov, position: [Math.sin(ang) * cam.radius, cam.height, Math.cos(ang) * cam.radius] }}
        onCreated={({ camera }) => camera.lookAt(0, 0, 0)}>
        <color attach="background" args={[p.bg]} />
        <ambientLight intensity={cfg.dark ? 0.25 : 0.6} />
        <directionalLight position={[4, 6, 3]} intensity={1.4} color={p.highlight} />
        <pointLight position={[-4, 2, -3]} intensity={18} color={p.accent2} />
        <CameraAim radius={cam.radius} height={cam.height} angle={ang} />
        {cfg.objects.map((o, i) => {
          const k = o.enterAt === undefined ? 1 : EASE.out(clamp((t - o.enterAt) / 0.7));
          const y = o.pos[1] - (1 - k) * 1.2;
          const rot = (o.spin ?? 0) * (t / 10) * Math.PI * 2;
          return (
            <mesh key={i} position={[o.pos[0], y, o.pos[2]]} rotation={[o.kind === "plane" ? -Math.PI / 2 : 0, rot, 0]} scale={interpolate(k, [0, 1], [0.6, 1])} visible={k > 0.01}>
              <Geo o={o} />
              <Mat o={o} p={p} />
            </mesh>
          );
        })}
      </ThreeCanvas>
      {cfg.title ? (
        <AbsoluteFill style={{ justifyContent: "flex-end", padding: "0 0 9% 7%", pointerEvents: "none" }}>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: height * 0.07, color: p.ink, opacity: titleK, transform: `translateY(${(1 - titleK) * 24}px)` }}>{cfg.title.text}</div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

// keeps the camera looking at the centre as it orbits (the canvas camera prop only sets the first frame)
const CameraAim: React.FC<{ radius: number; height: number; angle: number }> = ({ radius, height, angle }) => {
  const { camera } = useThree();
  camera.position.set(Math.sin(angle) * radius, height, Math.cos(angle) * radius);
  camera.lookAt(0, 0, 0);
  return null;
};
