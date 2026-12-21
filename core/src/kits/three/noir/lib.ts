// NoirStage library: seeded randomness, canvas textures, cached materials and a geometry batcher. No external assets:
// every texture is drawn on a canvas and every model is built from primitives, so a film has nothing to license.
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

export const rng = (seed: number) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const smooth = (a: number, b: number, x: number) => { const k = clamp01((x - a) / (b - a)); return k * k * (3 - 2 * k); };
export const outCubic = (k: number) => 1 - Math.pow(1 - clamp01(k), 3);
export type V3 = [number, number, number];

export const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void, o: { srgb?: boolean; repeat?: boolean } = {}) => {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d")!, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = o.srgb === false ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 2;
  if (o.repeat !== false) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
};
const speckle = (g: CanvasRenderingContext2D, w: number, h: number, n: number, a: number, r: () => number) => {
  for (let i = 0; i < n; i++) { const v = r() > 0.5 ? 255 : 0; g.fillStyle = `rgba(${v},${v},${v},${a * r()})`; const s = 1 + r() * 2.5; g.fillRect(r() * w, r() * h, s, s); }
};
const memo = <T,>(f: () => T) => { let v: T | undefined; return () => (v ??= f()); };

export const TEX = {
  brick: memo(() => canvasTex(512, 512, (g, w, h) => {              // 2 m x 2 m of wall
    const r = rng(3); g.fillStyle = "#6f665f"; g.fillRect(0, 0, w, h); const bh = h / 26, bw = w / 9;
    for (let y = 0; y < 26; y++) for (let x = -1; x < 10; x++) { const v = 0.78 + r() * 0.34; g.fillStyle = `rgb(${200 * v},${186 * v},${176 * v})`; g.fillRect((x + (y % 2) * 0.5) * bw + 1.5, y * bh + 1.5, bw - 3, bh - 3); }
    speckle(g, w, h, 5000, 0.12, r);
  })),
  asphalt: memo(() => canvasTex(512, 512, (g, w, h) => {
    const r = rng(9); g.fillStyle = "#8a8a8a"; g.fillRect(0, 0, w, h); speckle(g, w, h, 26000, 0.35, r);
    g.strokeStyle = "rgba(20,20,20,.5)"; for (let i = 0; i < 5; i++) { g.lineWidth = 1 + r() * 2; g.beginPath(); let x = r() * w, y = r() * h; g.moveTo(x, y); for (let k = 0; k < 9; k++) { x += (r() - 0.5) * 70; y += (r() - 0.3) * 50; g.lineTo(x, y); } g.stroke(); }
  })),
  wet: memo(() => canvasTex(512, 512, (g, w, h) => {                 // roughness: dark blotches = puddles
    const r = rng(21); g.fillStyle = "#b8b8b8"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) { const x = r() * w, y = r() * h, R = 30 + r() * 90; const gr = g.createRadialGradient(x, y, 0, x, y, R); gr.addColorStop(0, "rgba(40,40,40,.8)"); gr.addColorStop(1, "rgba(40,40,40,0)"); g.fillStyle = gr; g.fillRect(x - R, y - R, 2 * R, 2 * R); }
    speckle(g, w, h, 9000, 0.25, r);
  }, { srgb: false })),
  slabs: memo(() => canvasTex(512, 512, (g, w, h) => {
    const r = rng(5); g.fillStyle = "#a9a59e"; g.fillRect(0, 0, w, h); speckle(g, w, h, 16000, 0.2, r); g.strokeStyle = "rgba(30,28,26,.8)"; g.lineWidth = 5; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
  })),
  wood: memo(() => canvasTex(512, 512, (g, w, h) => {
    const r = rng(7); g.fillStyle = "#8a7560"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 240; i++) { g.strokeStyle = `rgba(${40 + r() * 40},${25 + r() * 25},15,${0.08 + r() * 0.2})`; g.lineWidth = 0.6 + r() * 2; const y = r() * h; g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(w * 0.3, y + (r() - 0.5) * 16, w * 0.6, y + (r() - 0.5) * 16, w, y); g.stroke(); }
  })),
};

const mats = new Map<string, THREE.Material>();
type MatOpt = { rough?: number; metal?: number; emissive?: string; glow?: number; map?: keyof typeof TEX; opacity?: number; side?: THREE.Side; flat?: boolean };
export const mat = (color: string, o: MatOpt = {}): THREE.MeshStandardMaterial => {
  const k = color + JSON.stringify(o); let m = mats.get(k) as THREE.MeshStandardMaterial | undefined;
  if (!m) {
    // rough, non-metal surfaces (brick, cloth, paper, bark) are Lambert: same look at night, a fraction of the shader cost
    const soft = (o.rough ?? 0.8) >= 0.75 && !o.metal, p = { color, flatShading: !!o.flat, side: o.side ?? THREE.FrontSide };
    m = soft ? (new THREE.MeshLambertMaterial(p) as unknown as THREE.MeshStandardMaterial) : new THREE.MeshStandardMaterial({ ...p, roughness: o.rough, metalness: o.metal ?? 0 });
    if (o.map) m.map = TEX[o.map]();
    if (o.emissive) { m.emissive = new THREE.Color(o.emissive); m.emissiveIntensity = o.glow ?? 1; }
    if (o.opacity !== undefined) { m.transparent = true; m.opacity = o.opacity; m.depthWrite = false; }
    mats.set(k, m);
  }
  return m;
};

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), UP = new THREE.Vector3(0, 1, 0);
export const xf = (p: V3, r: V3 = [0, 0, 0], s: V3 | number = 1) => new THREE.Matrix4().compose(new THREE.Vector3(...p), Q.setFromEuler(E.set(...r)).clone(), typeof s === "number" ? new THREE.Vector3(s, s, s) : new THREE.Vector3(...s));

/** box whose UVs are in metres (tile = metres per texture repeat), so brick and asphalt keep their scale */
export const boxM = (w: number, h: number, d: number, tile = 2) => {
  const g = new THREE.BoxGeometry(w, h, d); const uv = g.attributes.uv, n = g.attributes.normal;
  for (let i = 0; i < uv.count; i++) { const nx = Math.abs(n.getX(i)), ny = Math.abs(n.getY(i)); const U = nx > 0.5 ? d : w, V = ny > 0.5 ? d : h; uv.setXY(i, (uv.getX(i) * U) / tile, (uv.getY(i) * V) / tile); }
  return g;
};
export const beam = (a: V3, b: V3, r: number, seg = 8) => {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A); const g = new THREE.CylinderGeometry(r, r, d.length(), seg);
  g.applyMatrix4(M.compose(A.add(B).multiplyScalar(0.5), Q.setFromUnitVectors(UP, d.normalize()), new THREE.Vector3(1, 1, 1))); return g;
};

/** collects geometry per material and merges it: a street is a dozen draw calls instead of thousands */
export class Batch {
  private parts = new Map<THREE.Material, THREE.BufferGeometry[]>();
  add(g: THREE.BufferGeometry, m: THREE.Material, t?: THREE.Matrix4) {
    let h = g.index ? g.toNonIndexed() : g.clone(); if (t) h.applyMatrix4(t);
    for (const k of Object.keys(h.attributes)) if (!["position", "normal", "uv"].includes(k)) h.deleteAttribute(k);
    if (!h.attributes.uv) h.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(h.attributes.position.count * 2), 2));
    (this.parts.get(m) ?? this.parts.set(m, []).get(m)!).push(h); return this;
  }
  box(w: number, h: number, d: number, m: THREE.Material, p: V3, r?: V3) { return this.add(boxM(w, h, d), m, xf(p, r)); }
  build(shadow = true) {
    const g = new THREE.Group();
    this.parts.forEach((list, m) => { const mesh = new THREE.Mesh(mergeGeometries(list, false)!, m); const tr = (m as THREE.MeshStandardMaterial).transparent; mesh.castShadow = shadow && !tr; mesh.receiveShadow = shadow && !tr; g.add(mesh); });
    return g;
  }
}
export const mesh = (g: THREE.BufferGeometry, m: THREE.Material, p: V3 = [0, 0, 0], r: V3 = [0, 0, 0], s: V3 | number = 1) => {
  const o = new THREE.Mesh(g, m); o.position.set(...p); o.rotation.set(...r); typeof s === "number" ? o.scale.setScalar(s) : o.scale.set(...s); o.castShadow = o.receiveShadow = !(m as any).transparent; return o;
};
