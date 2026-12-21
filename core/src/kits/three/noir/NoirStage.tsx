// KIT "NoirStage": a night-documentary 3D stage in three.js - procedural sets, faceless posable figures, one lens
// (ambient occlusion, depth of field, bloom, grade, grain) and hard cuts. A film is a list of shots; each shot builds its
// set once and is then a pure function of time, so a render is deterministic. Text sits on top as HTML, optionally pinned
// to a 3D point. Render: npx remotion render <entry> <Id> out/x.mp4 --gl=swangle (CPU) or --gl=angle (GPU).
import React, { useEffect, useMemo, useRef } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { Look, Pipeline } from "./pipeline";
import { V3 } from "./lib";

export type Cam = { pos: V3; look: V3; fov?: number; roll?: number };
/** s = seconds into the shot, k = 0..1 through it, t = film time */
export type Clock = { s: number; k: number; t: number; dur: number };
export type Shot = {
  id: string; from: number; to: number;
  build: (scene: THREE.Scene) => (c: Clock) => void;              // builds the set, returns the per-frame update
  cam: (c: Clock) => Cam; look: Look | ((c: Clock) => Look);
  overlay?: (c: Clock, pin: (p: V3) => { x: number; y: number }) => React.ReactNode;
};
const place = (cam: THREE.PerspectiveCamera, c: Cam, t: number) => {
  cam.fov = c.fov ?? 35; const n = 0.0025 * c.pos.reduce((a, v, i) => Math.max(a, Math.abs(v - c.look[i])), 1);        // a breath of handheld
  cam.position.set(c.pos[0] + Math.sin(t * 0.9) * n, c.pos[1] + Math.sin(t * 1.3 + 1) * n * 0.7, c.pos[2]); cam.up.set(Math.sin(c.roll ?? 0), Math.cos(c.roll ?? 0), 0); cam.lookAt(...c.look); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
const clock = (s: Shot, t: number): Clock => ({ s: t - s.from, k: Math.min(1, Math.max(0, (t - s.from) / (s.to - s.from))), t, dur: s.to - s.from });

// what chrome and wet paint reflect: a dark street with a cool sky strip and a few warm lamps (no HDR file needed)
const envMap = (gl: THREE.WebGLRenderer) => {
  const s = new THREE.Scene(); s.background = new THREE.Color("#05070c"); const add = (c: string, p: V3, w: number, h: number, k: number) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(...p); m.lookAt(0, 0, 0); s.add(m); };
  add("#5f86bd", [0, 9, 0], 22, 14, 0.5); add("#ffb260", [5, 5, 3], 1.6, 0.8, 16); add("#ffb260", [-6, 4.5, -4], 1.4, 0.8, 12); add("#ffc588", [-7, 0.8, 3], 2, 1.6, 2); add("#8fb2e6", [2, 1, -9], 14, 1.2, 0.8); add("#1a1511", [0, -5, 0], 30, 30, 1);
  const g = new THREE.PMREMGenerator(gl), t = g.fromScene(s, 0.02).texture; g.dispose(); return t;
};

const Director: React.FC<{ shot: Shot; t: number; w: number; h: number; scale: number }> = ({ shot, t, w, h, scale }) => {
  const { gl } = useThree(); const now = useRef(t); now.current = t; const cur = useRef(shot); cur.current = shot;
  const pipe = useMemo(() => new Pipeline(gl, w, h, scale), [gl, w, h, scale]); const env = useMemo(() => envMap(gl), [gl]); const cam = useMemo(() => new THREE.PerspectiveCamera(35, w / h, 0.1, 160), [w, h]);
  const set = useMemo(() => { const scene = new THREE.Scene(); const update = shot.build(scene); scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.isMeshStandardMaterial && !m.envMap && (m.metalness > 0 || m.roughness < 0.5)) { m.envMap = env; m.envMapIntensity = 0.32; m.needsUpdate = true; } }); return { scene, update }; }, [shot, env]);
  useEffect(() => () => { set.scene.traverse((o) => { const l = o as THREE.SpotLight; if (l.isLight && l.shadow) l.shadow.map?.dispose(); if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).geometry.dispose(); }); }, [set]);
  useFrame(() => { const s = cur.current, c = clock(s, now.current); set.update(c); place(cam, s.cam(c), c.t); pipe.render(set.scene, cam, typeof s.look === "function" ? s.look(c) : s.look, c.t); }, 1);
  return null;
};
export const NoirStage: React.FC<{ shots: Shot[]; renderScale?: number; children?: React.ReactNode }> = ({ shots, renderScale = 1, children }) => {
  const { fps, width, height } = useVideoConfig(); const t = useCurrentFrame() / fps; const shot = shots.find((s) => t < s.to - 1e-6) ?? shots[shots.length - 1]; const c = clock(shot, t);
  const probe = useMemo(() => new THREE.PerspectiveCamera(35, width / height, 0.1, 160), [width, height]);
  const pin = (p: V3) => { place(probe, shot.cam(c), t); const v = new THREE.Vector3(...p).project(probe); return { x: ((v.x + 1) / 2) * width, y: ((1 - v.y) / 2) * height }; };
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={width} height={height} gl={{ antialias: false, powerPreference: "high-performance" }}><Director shot={shot} t={t} w={width} h={height} scale={renderScale} /></ThreeCanvas>
      {shot.overlay ? <AbsoluteFill>{shot.overlay(c, pin)}</AbsoluteFill> : null}
      {children}
    </AbsoluteFill>
  );
};
/** the usual night rig: cool sky fill, one shadow-casting key and any number of plain spots */
export const nightRig = (scene: THREE.Scene, o: { fog?: [string, number]; sky?: [string, string, number]; key?: { pos: V3; to: V3; color: string; power: number; angle?: number; soft?: number; far?: number }; spots?: { pos: V3; to: V3; color: string; power: number; angle?: number }[] }) => {
  const [fc, fd] = o.fog ?? ["#070b12", 0.02]; scene.background = new THREE.Color(fc); scene.fog = new THREE.FogExp2(fc, fd); const [a, b, p] = o.sky ?? ["#3a4f70", "#0c0a08", 0.5]; scene.add(new THREE.HemisphereLight(a, b, p));
  const mk = (s: { pos: V3; to: V3; color: string; power: number; angle?: number }, shadow: boolean) => { const l = new THREE.SpotLight(s.color, s.power, 0, s.angle ?? 0.8, 0.7, 2); l.position.set(...s.pos); l.target.position.set(...s.to); scene.add(l, l.target); if (shadow) { l.castShadow = true; l.shadow.mapSize.set(1536, 1536); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.03; l.shadow.radius = 3; l.shadow.camera.near = 0.2; l.shadow.camera.far = (s as any).far ?? 40; } return l; };
  return { key: o.key ? mk(o.key, true) : undefined, spots: (o.spots ?? []).map((s) => mk(s, false)) };
};
