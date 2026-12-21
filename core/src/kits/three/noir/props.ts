// NoirStage props: procedural 3D models in metres (front = +z, up = +y). Faceless clay figures with posable joints,
// a 1970s full-size sedan, a row-house street, office and kitchen furniture. All original, built from primitives.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { Batch, V3, beam, boxM, canvasTex, lerp, mat, mesh, rng, xf } from "./lib";

const HP = Math.PI / 2;
export const at = <T extends THREE.Object3D>(o: T, p: V3, ry = 0, s = 1) => { o.position.set(...p); o.rotation.y = ry; o.scale.setScalar(s); return o; };
const rbox = (w: number, h: number, d: number, r = 0.02) => new RoundedBoxGeometry(w, h, d, 3, r);

// ---------------------------------------------------------------- figure
export type Outfit = { top: string; legs: string; skin?: string; hair?: string; coat?: number; skirt?: boolean; cap?: boolean; bun?: boolean; tie?: boolean; bald?: boolean; shoes?: string };
export type Pose = { lean?: number; twist?: number; head?: [number, number]; hipY?: number; hipL?: number; hipR?: number; kneeL?: number; kneeR?: number; shL?: V3; shR?: V3; elL?: number; elR?: number };
export type Figure = { root: THREE.Group; pose: (p: Pose) => void; handR: THREE.Group; handL: THREE.Group; head: THREE.Group };
const lathe = (pts: [number, number][], m: THREE.Material, sz = 0.62) => { const g = new THREE.LatheGeometry(new THREE.SplineCurve(pts.map((p) => new THREE.Vector2(...p))).getPoints(28), 28); const o = mesh(g, m); o.scale.z = sz; return o; };
const limb = (r0: number, r1: number, len: number, m: THREE.Material) => { const g = new THREE.Group(); const c = mesh(new THREE.CylinderGeometry(r0, r1, len, 16, 1), m, [0, -len / 2, 0]); g.add(c, mesh(new THREE.SphereGeometry(r0, 16, 12), m), mesh(new THREE.SphereGeometry(r1, 16, 12), m, [0, -len, 0])); return g; };

export const figure = (o: Outfit): Figure => {
  const top = mat(o.top, { rough: 0.92 }), leg = mat(o.legs, { rough: 0.92 }), skin = mat(o.skin ?? "#b9a596", { rough: 0.6, emissive: o.skin ?? "#b9a596", glow: 0.035 }), hair = mat(o.hair ?? "#1b1512", { rough: 0.7 }), shoe = mat(o.shoes ?? "#15110f", { rough: 0.35 });
  const root = new THREE.Group(), hips = new THREE.Group(), chest = new THREE.Group(), neck = new THREE.Group(); root.add(hips); hips.position.y = 0.94; hips.add(chest);
  chest.add(lathe([[0.001, -0.06], [0.165, -0.05], [0.158, 0.08], [0.172, 0.24], [0.2, 0.37], [0.196, 0.44], [0.15, 0.5], [0.075, 0.532], [0.001, 0.54]], top));
  hips.add(lathe([[0.001, -0.12], [0.13, -0.11], [0.168, 0], [0.16, 0.07], [0.001, 0.08]], o.coat ? top : leg, 0.7));
  chest.add(mesh(new THREE.TorusGeometry(0.068, 0.02, 10, 24), top, [0, 0.535, 0.004], [HP - 0.25, 0, 0]));
  if (o.tie) chest.add(mesh(new THREE.ConeGeometry(0.055, 0.2, 3), mat("#d8d2c6"), [0, 0.43, 0.088], [Math.PI + 0.16, 0, 0], [1, 1, 0.3]), mesh(boxM(0.035, 0.26, 0.012), mat("#3a1614"), [0, 0.37, 0.119], [-0.06, 0, 0]));
  // head: an egg with a jaw, no features
  neck.position.y = 0.53; chest.add(neck); neck.add(mesh(new THREE.CylinderGeometry(0.048, 0.056, 0.12, 16), skin, [0, 0.03, 0]));
  const hg = new THREE.SphereGeometry(0.1, 32, 24); { const p = hg.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 0.1, k = y < 0 ? 1 - 0.26 * y * y : 1; p.setXYZ(i, p.getX(i) * 0.88 * k, p.getY(i) * 1.3, p.getZ(i) * 1.02 * (y < 0 ? 1 - 0.1 * y * y : 1) + (y < -0.2 ? 0.012 : 0)); } hg.computeVertexNormals(); }
  const head = new THREE.Group(); head.position.set(0, 0.2, 0.018); neck.add(head); head.add(mesh(hg, skin), mesh(new THREE.SphereGeometry(0.017, 10, 8), skin, [0.088, -0.005, -0.005], [0, 0, 0], [0.5, 1.3, 1]), mesh(new THREE.SphereGeometry(0.017, 10, 8), skin, [-0.088, -0.005, -0.005], [0, 0, 0], [0.5, 1.3, 1]));
  if (!o.bald) { head.add(mesh(new THREE.SphereGeometry(0.108, 28, 16, 0, Math.PI * 2, 0, HP * 1.12), hair, [0, 0.022, -0.012], [-0.42, 0, 0], [0.9, 1.14, 1.04])); }
  if (o.bun) head.add(mesh(new THREE.SphereGeometry(0.06, 18, 12), hair, [0, 0.03, -0.12]), mesh(new THREE.SphereGeometry(0.1, 20, 14), hair, [0, -0.03, -0.045], [0, 0, 0], [0.96, 1.1, 0.75]));
  if (o.cap) { const navy = mat("#10182a", { rough: 0.7 }); head.add(mesh(new THREE.CylinderGeometry(0.132, 0.106, 0.05, 32), navy, [0, 0.118, -0.008], [0.07, 0, 0]), mesh(new THREE.CylinderGeometry(0.106, 0.103, 0.034, 32), mat("#05070c", { rough: 0.3 }), [0, 0.079, -0.006], [0.07, 0, 0]), mesh(new THREE.CylinderGeometry(0.098, 0.098, 0.007, 28, 1, false, -1.0, 2.0), mat("#05060a", { rough: 0.15 }), [0, 0.066, 0.05], [0.2, 0, 0]), mesh(new THREE.CircleGeometry(0.02, 8), mat("#c9a94a", { metal: 0.9, rough: 0.3 }), [0, 0.118, 0.115])); chest.add(mesh(new THREE.CircleGeometry(0.026, 6), mat("#c9a94a", { metal: 0.9, rough: 0.3 }), [0.085, 0.36, 0.118], [-0.1, 0.35, 0])); hips.add(mesh(new THREE.TorusGeometry(0.163, 0.019, 8, 32), mat("#0a0a0a", { rough: 0.4 }), [0, 0.06, 0], [HP, 0, 0], [1, 0.72, 1.6])); }
  const arm = (s: number) => { const sh = new THREE.Group(); sh.position.set(0.176 * s, 0.445, 0); chest.add(sh); sh.add(limb(0.056, 0.044, 0.28, top)); const el = new THREE.Group(); el.position.y = -0.28; sh.add(el); el.add(limb(0.044, 0.034, 0.24, top)); const h = new THREE.Group(); h.position.y = -0.26; el.add(h); h.add(mesh(new THREE.SphereGeometry(0.04, 14, 10), skin, [0, -0.03, 0], [0, 0, 0], [0.62, 1.35, 1]), mesh(new THREE.SphereGeometry(0.016, 8, 6), skin, [0, -0.02, 0.036], [0.4, 0, 0], [1, 2, 1])); return { sh, el, h }; };
  const legJ = (s: number) => { const th = new THREE.Group(); th.position.set(0.085 * s, -0.04, 0); hips.add(th); const cloth = o.skirt ? skin : leg; th.add(limb(0.084, 0.058, 0.43, cloth)); const kn = new THREE.Group(); kn.position.y = -0.43; th.add(kn); kn.add(limb(0.058, o.skirt ? 0.036 : 0.05, 0.39, cloth)); const f = mesh(rbox(0.085, 0.07, 0.25, 0.03), shoe, [0, -0.43, 0.055]); kn.add(f); return { th, kn }; };
  const L = arm(1), R = arm(-1), lL = legJ(1), lR = legJ(-1); let skirt: THREE.Mesh | undefined;
  if (o.coat || o.skirt) { const len = o.coat ?? 0.5; skirt = lathe([[0.165, 0.06], [0.19, -0.05], [0.225, -len * 0.5], [0.265, -len]], mat(o.top, { rough: 0.92, side: THREE.DoubleSide }), 0.92); hips.add(skirt); }
  const pose = (p: Pose) => {                                        // shoulders are [forward, inward, outward] in radians
    hips.position.y = 0.94 + (p.hipY ?? 0); chest.rotation.set(p.lean ?? 0, p.twist ?? 0, 0); neck.rotation.set(p.head?.[0] ?? 0, p.head?.[1] ?? 0, 0);
    lL.th.rotation.x = -(p.hipL ?? 0); lR.th.rotation.x = -(p.hipR ?? 0); lL.kn.rotation.x = p.kneeL ?? 0; lR.kn.rotation.x = p.kneeR ?? 0;
    const a = p.shL ?? [0, 0, 0.09], b = p.shR ?? [0, 0, 0.09]; L.sh.rotation.set(-a[0], -a[1], a[2]); R.sh.rotation.set(-b[0], b[1], -b[2]); L.el.rotation.x = -(p.elL ?? 0.15); R.el.rotation.x = -(p.elR ?? 0.15);
    if (skirt) { skirt.rotation.x = -((p.hipL ?? 0) + (p.hipR ?? 0)) * 0.35; skirt.visible = (p.hipL ?? 0) + (p.hipR ?? 0) < 1.6; }
  };
  pose({}); return { root, pose, handR: R.h, handL: L.h, head: neck };
};
/** a natural walk: phase in cycles (one cycle = 1.42 m at stride 1) */
export const walk = (phase: number, k = 1, extra: Pose = {}): Pose => {
  const a = phase * Math.PI * 2, s = Math.sin(a), hip = 0.46 * k; const knee = (x: number) => 0.08 + 0.95 * k * Math.max(0, Math.sin(x + 1.15)) ** 2 * (Math.cos(x) > -0.25 ? 1 : 0.35);
  return { hipY: -0.018 * k + 0.02 * k * Math.cos(a * 2 + 0.3), hipL: s * hip + 0.05, hipR: -s * hip + 0.05, kneeL: knee(a - 0.35), kneeR: knee(a - 0.35 + Math.PI), shL: [-s * 0.42 * k, 0, 0.08], shR: [s * 0.42 * k, 0, 0.08], elL: 0.3 + 0.12 * s, elR: 0.3 - 0.12 * s, lean: 0.045 * k, twist: s * 0.09 * k, ...extra };
};
export const SIT: Pose = { hipY: -0.46, hipL: 1.5, hipR: 1.5, kneeL: 1.5, kneeR: 1.5 };

export const dog = (color = "#d8cdbd") => {
  const g = new THREE.Group(), m = mat(color, { rough: 1 }), dk = mat("#1a1412"); const legs: THREE.Group[] = [];
  g.add(mesh(new THREE.CapsuleGeometry(0.105, 0.26, 8, 18), m, [0, 0.31, 0], [HP, 0, 0]), mesh(new THREE.CapsuleGeometry(0.062, 0.1, 6, 14), m, [0, 0.41, 0.2], [0.7, 0, 0]), mesh(new THREE.SphereGeometry(0.082, 20, 14), m, [0, 0.51, 0.27], [0, 0, 0], [0.92, 0.95, 1.05]), mesh(new THREE.CapsuleGeometry(0.036, 0.06, 6, 12), m, [0, 0.485, 0.36], [HP, 0, 0]), mesh(new THREE.SphereGeometry(0.016, 8, 8), dk, [0, 0.5, 0.425]));
  for (const s of [1, -1]) g.add(mesh(new THREE.SphereGeometry(0.045, 12, 8), mat("#a8967f", { rough: 1 }), [0.08 * s, 0.5, 0.25], [0, 0, 0.25 * s], [0.4, 1.35, 0.8]));
  const tail = new THREE.Group(); tail.position.set(0, 0.38, -0.22); tail.add(mesh(new THREE.CapsuleGeometry(0.018, 0.15, 4, 8), m, [0, 0.08, -0.03], [-0.4, 0, 0])); g.add(tail);
  for (const [x, z] of [[0.06, 0.15], [-0.06, 0.15], [0.06, -0.16], [-0.06, -0.16]]) { const l = new THREE.Group(); l.position.set(x, 0.27, z); l.add(mesh(new THREE.CylinderGeometry(0.03, 0.021, 0.25, 10), m, [0, -0.125, 0]), mesh(new THREE.SphereGeometry(0.028, 10, 8), m, [0, -0.25, 0.012])); g.add(l); legs.push(l); }
  return { root: g, step: (p: number, t: number) => { const a = p * Math.PI * 2; legs.forEach((l, i) => (l.rotation.x = Math.sin(a + (i === 0 || i === 3 ? 0 : Math.PI)) * 0.5)); tail.rotation.z = Math.sin(t * 9) * 0.4; } };
};

// ---------------------------------------------------------------- 1970 full-size sedan (5.4 m)
export const sedan = (paint: string, o: { lights?: boolean; plate?: string; open?: boolean } = {}) => {
  const g = new THREE.Group(), B = new Batch(); const body = mat(paint, { rough: 0.32, metal: 0.05 }), chrome = mat("#d6dade", { rough: 0.14, metal: 1 }), rub = mat("#0c0c0d", { rough: 0.9 }), dark = mat("#0a0b0d", { rough: 0.6 });
  const s = new THREE.Shape(); const wf = 1.68, wr = -1.52, R = 0.4;
  s.moveTo(-2.62, 0.42); s.lineTo(wr - R, 0.3); s.absarc(wr, 0.33, R, Math.PI, 0, true); s.lineTo(wf - R, 0.28); s.absarc(wf, 0.33, R, Math.PI, 0, true); s.lineTo(2.6, 0.38);
  s.quadraticCurveTo(2.74, 0.62, 2.7, 0.8); s.quadraticCurveTo(2.62, 0.9, 2.3, 0.915); s.lineTo(0.98, 0.955); if (o.open) { s.lineTo(0.94, 0.42); s.lineTo(-1.5, 0.42); } s.lineTo(-1.5, 0.975); s.lineTo(-2.45, 0.925); s.quadraticCurveTo(-2.7, 0.88, -2.7, 0.7); s.closePath();
  const bg = new THREE.ExtrudeGeometry(s, { depth: 1.78, bevelEnabled: true, bevelThickness: 0.09, bevelSize: 0.055, bevelSegments: 5, curveSegments: 20 }); bg.translate(0, 0, -0.89); bg.rotateY(-HP); B.add(bg, body);
  // crease line and chrome strip along the flank, wheel-arch darkness, floor
  for (const x of [0.985, -0.985]) { B.box(0.02, 0.022, 4.9, chrome, [x, 0.56, 0]); B.box(0.012, 0.012, 5, dark, [x, 0.78, 0]); for (const z of [0.42, -0.62]) { B.box(0.012, 0.4, 0.012, dark, [x * 0.998, 0.72, z - 0.5]); B.box(0.03, 0.025, 0.15, chrome, [x, 0.83, z - 0.3]); } }
  if (o.open) for (const x of [0.95, -0.95]) B.add(rbox(0.09, 0.62, 2.52, 0.03), body, xf([x, 0.66, -0.27])); else B.box(1.6, 0.4, 4.6, dark, [0, 0.45, 0]);
  // greenhouse: pillars, roof, glass
  const y0 = 0.965, y1 = 1.4, b: V3[] = [[0.84, y0, 1.0], [-0.84, y0, 1.0], [-0.84, y0, -1.62], [0.84, y0, -1.62]], tp: V3[] = [[0.64, y1, 0.32], [-0.64, y1, 0.32], [-0.64, y1, -1.08], [0.64, y1, -1.08]];
  for (let i = 0; i < 4; i++) B.add(beam(b[i], tp[i], i < 2 ? 0.028 : 0.05), i < 2 ? chrome : body);
  for (const x of [1, -1]) { B.add(beam([0.86 * x, y0, -0.32], [0.66 * x, y1, -0.36], 0.024), body); B.add(beam([0.85 * x, y0, 0.98], [0.85 * x, y0, -1.6], 0.014), chrome); B.add(beam([0.66 * x, y1 - 0.01, 0.32], [0.66 * x, y1 - 0.01, -1.08], 0.02), chrome); }
  B.add(rbox(1.36, 0.07, 1.5, 0.034), body, xf([0, y1 + 0.02, -0.38]));
  const quad = (a: V3, c: V3, d: V3, e: V3) => { const q = new THREE.BufferGeometry(); q.setAttribute("position", new THREE.Float32BufferAttribute([...a, ...c, ...d, ...a, ...d, ...e], 3)); q.computeVertexNormals(); return q; };
  const glass = mat(o.open ? "#6d8290" : "#0b1116", { rough: 0.06, metal: 0.4, opacity: o.open ? 0.14 : 0.86, side: THREE.DoubleSide });
  B.add(quad(b[1], b[0], tp[0], tp[1]), glass).add(quad(b[3], b[2], tp[2], tp[3]), glass); B.add(quad(b[2], b[1], tp[1], tp[2]), glass); if (!o.open) B.add(quad(b[0], b[3], tp[3], tp[0]), glass);
  // seats and wheel (seen when the glass is open)
  if (o.open) { const seat = mat("#2b2320", { rough: 0.7 }); for (const z of [-0.52, -1.36]) { B.add(rbox(1.6, 0.66, 0.16, 0.06), seat, xf([0, 0.84, z], [-0.18, 0, 0])); B.add(rbox(1.6, 0.16, 0.5, 0.06), seat, xf([0, 0.49, z + 0.3])); } B.add(new THREE.TorusGeometry(0.19, 0.014, 10, 36), rub, xf([0.4, 1.06, 0.36], [-0.45, 0, 0])); B.add(rbox(1.6, 0.12, 0.25, 0.04), dark, xf([0, 1.0, 0.78])); }
  // front: grille, four lamps, bumper; rear: lamps, bumper, plates
  B.box(1.72, 0.2, 0.05, dark, [0, 0.72, 2.775]); for (let i = 0; i < 9; i++) B.box(1.0, 0.007, 0.02, chrome, [0, 0.635 + i * 0.021, 2.805]);
  const lamp = o.lights ? mat("#fff3d2", { emissive: "#ffe2a8", glow: 6 }) : mat("#aeb4b8", { rough: 0.12, metal: 0.6 }); for (const x of [0.6, 0.78]) for (const k of [1, -1]) { B.add(new THREE.CylinderGeometry(0.078, 0.078, 0.03, 24), lamp, xf([x * k, 0.72, 2.81], [HP, 0, 0])); B.add(new THREE.TorusGeometry(0.082, 0.009, 8, 28), chrome, xf([x * k, 0.72, 2.825])); }
  B.add(rbox(1.98, 0.14, 0.14, 0.05), chrome, xf([0, 0.5, 2.8])); B.add(rbox(1.98, 0.14, 0.14, 0.05), chrome, xf([0, 0.5, -2.78]));
  const tail = mat("#5a0a08", { rough: 0.25, emissive: "#ff1a0a", glow: o.lights ? 5 : 0.25 }); for (const k of [1, -1]) B.add(rbox(0.46, 0.13, 0.05, 0.02), tail, xf([0.62 * k, 0.74, -2.75]));
  const plate = new THREE.MeshStandardMaterial({ roughness: 0.5, map: canvasTex(256, 128, (c, w, h) => { c.fillStyle = "#d9862b"; c.fillRect(0, 0, w, h); c.fillStyle = "#14203c"; c.font = "bold 74px Arial"; c.textAlign = "center"; c.fillText(o.plate ?? "000 NYC", w / 2, 84); c.font = "bold 20px Arial"; c.fillText("NEW YORK", w / 2, 116); }) });
  g.add(mesh(new THREE.PlaneGeometry(0.3, 0.15), plate, [0, 0.5, 2.875]), mesh(new THREE.PlaneGeometry(0.3, 0.15), plate, [0, 0.74, -2.785], [0, Math.PI, 0]));
  for (const z of [wf, wr]) for (const x of [0.87, -0.87]) { B.add(new THREE.TorusGeometry(0.25, 0.098, 14, 32), rub, xf([x, 0.345, z], [0, HP, 0])); B.add(new THREE.CylinderGeometry(0.2, 0.2, 0.13, 28), mat("#77736a", { rough: 0.4, metal: 0.6 }), xf([x, 0.345, z], [0, 0, HP])); B.add(new THREE.SphereGeometry(0.12, 20, 10), chrome, xf([x + Math.sign(x) * 0.055, 0.345, z], [0, 0, 0], [0.35, 1, 1])); }
  for (const k of [1, -1]) B.add(beam([0.3 * k, 0.972, 1.02], [0.3 * k - 0.52, 1.02, 0.93], 0.008), dark);
  B.add(rbox(0.05, 0.09, 0.16, 0.02), chrome, xf([1.04, 1.03, 0.72])); g.add(B.build()); return g;
};

// ---------------------------------------------------------------- street furniture
export const hydrant = (color = "#a3231a") => {
  const B = new Batch(), m = mat(color, { rough: 0.45, metal: 0.2 }), c = mat("#b9b4a8", { rough: 0.4, metal: 0.6 }); const P = (p: [number, number][]) => new THREE.LatheGeometry(p.map((q) => new THREE.Vector2(...q)), 48);
  B.add(P([[0, 0], [0.17, 0], [0.17, 0.05], [0.115, 0.06], [0.11, 0.1], [0.105, 0.52], [0.14, 0.53], [0.14, 0.58], [0.122, 0.59], [0.121, 0.62], [0.115, 0.655], [0.103, 0.69], [0.085, 0.72], [0.06, 0.745], [0.034, 0.757], [0, 0.76]]), m); B.add(new THREE.CylinderGeometry(0.028, 0.034, 0.06, 5), m, xf([0, 0.795, 0]));
  for (const [x, z] of [[0.245, 0], [-0.245, 0]] as const) B.add(new THREE.CylinderGeometry(0.02, 0.024, 0.05, 5), c, xf([x, 0.44, z], [0, 0, HP])); B.add(new THREE.CylinderGeometry(0.026, 0.03, 0.05, 5), c, xf([0, 0.4, 0.24], [HP, 0, 0]));
  for (const k of [1, -1]) { B.add(new THREE.CylinderGeometry(0.055, 0.055, 0.1, 20), m, xf([0.14 * k, 0.44, 0], [0, 0, HP])); B.add(new THREE.CylinderGeometry(0.06, 0.06, 0.035, 8), c, xf([0.2 * k, 0.44, 0], [0, 0, HP])); }
  B.add(new THREE.CylinderGeometry(0.075, 0.075, 0.1, 24), m, xf([0, 0.4, 0.14], [HP, 0, 0])); B.add(new THREE.CylinderGeometry(0.082, 0.082, 0.04, 8), c, xf([0, 0.4, 0.2], [HP, 0, 0]));
  for (let i = 0; i < 8; i++) B.add(new THREE.CylinderGeometry(0.012, 0.012, 0.03, 6), c, xf([Math.cos((i * Math.PI) / 4) * 0.147, 0.06, Math.sin((i * Math.PI) / 4) * 0.147])); return B.build();
};
export const glowCone = (r: number, h: number, color: string, a: number) => {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(color) }, a: { value: a } }, vertexShader: "varying vec2 u; varying vec3 n, e; void main(){ u = uv; n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position, 1.); e = -p.xyz; gl_Position = projectionMatrix * p; }", fragmentShader: "varying vec2 u; varying vec3 n, e; uniform vec3 c; uniform float a; void main(){ float f = pow(abs(dot(normalize(n), normalize(e))), 2.2); gl_FragColor = vec4(c * a * f * u.y * u.y, 1.); }" });
  const o = new THREE.Mesh(new THREE.ConeGeometry(r, h, 48, 1, true), m); o.position.y = -h / 2; const g = new THREE.Group(); g.add(o); return g;
};
export const lampPost = (on = true, reach = 2.2, color = "#ffb45e") => {
  const B = new Batch(), m = mat("#2c302e", { rough: 0.5, metal: 0.5 }); B.add(new THREE.CylinderGeometry(0.06, 0.1, 7, 16), m, xf([0, 3.5, 0])); B.add(new THREE.CylinderGeometry(0.16, 0.2, 0.5, 16), m, xf([0, 0.25, 0]));
  const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, 6.7, 0), new THREE.Vector3(-reach * 0.4, 7.35, 0), new THREE.Vector3(-reach, 7.45, 0)]); B.add(new THREE.TubeGeometry(c, 20, 0.04, 8), m); B.add(rbox(0.7, 0.14, 0.26, 0.06), m, xf([-reach - 0.2, 7.45, 0]));
  B.add(new THREE.SphereGeometry(0.12, 20, 10), mat(on ? "#fff" : "#555", on ? { emissive: color, glow: 22 } : {}), xf([-reach - 0.25, 7.37, 0], [0, 0, 0], [1.7, 0.55, 0.9]));
  const g = B.build(); if (on) { const k = glowCone(3.1, 7.2, color, 0.075); k.position.set(-reach - 0.25, 7.35, 0); g.add(k); } return g;
};
export const tree = (seed: number, h = 6) => {
  const B = new Batch(), r = rng(seed), bark = mat("#2b221b", { rough: 1 }), leaf = mat("#1d2b1c", { rough: 1, flat: true }); B.add(beam([0, 0, 0], [0.1, h * 0.55, 0.05], 0.11), bark); for (let i = 0; i < 5; i++) { const a = r() * 6.28; B.add(beam([0.08, h * (0.4 + r() * 0.12), 0.04], [Math.cos(a) * 1.1, h * (0.62 + r() * 0.2), Math.sin(a) * 1.1], 0.045), bark); }
  for (let i = 0; i < 170; i++) { const a = r() * 6.28, q = Math.sqrt(r()) * 1.9, y = h * 0.78 + (r() - 0.5) * 2.5 * Math.sqrt(Math.max(0, 1 - (q / 2) ** 2)); B.add(new THREE.IcosahedronGeometry(0.2 + r() * 0.26, 0), leaf, xf([Math.cos(a) * q, y, Math.sin(a) * q], [r() * 3, r() * 3, 0], [1, 0.55, 1])); } return B.build();
};
export type House = { w?: number; floors?: number; brick?: string; lit?: number; seed: number; porch?: boolean };
/** a brick row house, facade on the plane x = 0 looking towards -x, along +z */
const house = (B: Batch, z: number, o: House) => {
  const r = rng(o.seed), w = o.w ?? 6, fl = o.floors ?? 3, H = 0.9 + fl * 3.1, wall = mat(o.brick ?? "#7a4a3a", { map: "brick", rough: 0.95 }), stone = mat("#8d8478", { rough: 0.9 }), frame = mat("#1c1a18", { rough: 0.6 }), rail = mat("#0d0d0e", { rough: 0.5, metal: 0.5 });
  B.box(7, H, w, wall, [3.5, H / 2, z]); B.box(0.35, 0.28, w, stone, [-0.1, H - 0.05, z]); for (let i = 0; i < 10; i++) B.box(0.22, 0.22, 0.12, stone, [-0.12, H - 0.28, z - w / 2 + (i + 0.5) * (w / 10)]); B.box(0.12, 0.9, w, stone, [0, 0.45, z]);
  for (let f = 0; f < fl; f++) for (let c = 0; c < 3; c++) { const zz = z + (c - 1) * (w / 3.1), y = 0.9 + f * 3.1 + 1.55; const door = f === 0 && c === 0; const hh = door ? 2.5 : 1.75, yy = door ? 0.9 + 1.25 : y, ww = door ? 1.15 : 1;
    const on = r() < (o.lit ?? 0.25); const warm = ["#ffb765", "#ffca85", "#f29a4c"][Math.floor(r() * 3)];
    B.box(0.1, hh + 0.22, ww + 0.22, stone, [-0.01, yy, zz]); B.box(0.12, hh, ww, door ? mat("#2a1711", { rough: 0.5 }) : frame, [-0.02, yy, zz]);
    if (!door) { for (const k of [1, -1]) B.box(0.05, hh / 2 - 0.09, ww - 0.14, on ? mat(warm, { emissive: warm, glow: 0.5 + Math.floor(r() * 3) * 0.35 }) : mat("#0a1016", { rough: 0.08, metal: 0.5 }), [-0.07, yy + (k * hh) / 4, zz]); B.box(0.24, 0.1, ww + 0.36, stone, [-0.08, yy - hh / 2 - 0.12, zz]); if (r() < 0.13 && f > 0) { B.box(0.5, 0.42, 0.62, mat("#6f706c", { rough: 0.7 }), [-0.25, yy - hh / 2 + 0.24, zz]); } }
    else { for (let s = 0; s < 5; s++) B.box(0.3 + s * 0.3, 0.18, 1.5, stone, [-(1.65 - s * 0.3) + (0.3 + s * 0.3) / 2 - 0.0, 0.09 + (s) * 0.18, zz]); for (const k of [0.75, -0.75]) { B.add(beam([-1.6, 1.0, zz + k], [-0.05, 1.85, zz + k], 0.025), rail); for (let s = 0; s < 6; s++) B.add(beam([-1.6 + s * 0.3, 0.05 + s * 0.16, zz + k], [-1.6 + s * 0.3, 1.0 + s * 0.165, zz + k], 0.012), rail); } B.add(new THREE.SphereGeometry(0.1, 12, 10), mat("#ddd", o.porch === false ? {} : { emissive: "#ffc27a", glow: 5 }), xf([-0.2, 3.5, zz])); } }
};
export type StreetOpts = { seed?: number; len?: number; cars?: [number, number, string][]; lamps?: [number, number][]; lit?: number; wet?: number; brick?: string[]; floors?: number[]; left?: boolean; trees?: [number, number][]; porch?: boolean };
/** a residential block along z: road x -4.5..4.5, kerbs, sidewalks to 7.6, houses behind; wet asphalt mirrors the lights */
export const street = (o: StreetOpts = {}) => {
  const g = new THREE.Group(), up = new THREE.Group(), B = new Batch(), r = rng(o.seed ?? 1), L = o.len ?? 60; const tones = o.brick ?? ["#7a4a3a", "#8a6a55", "#6d3f34", "#907a66", "#5f4a42"];
  for (const side of o.left === false ? [1] : [1, -1]) { const H = new Batch(); let i = 0; for (let z = -L / 2; z < L / 2; z += 6) house(H, z + 3, { seed: Math.floor(r() * 1e6), brick: tones[(i++ + (side > 0 ? 0 : 2)) % tones.length], floors: (o.floors ?? [3, 3, 2, 3])[i % (o.floors ?? [3, 3, 2, 3]).length], lit: o.lit, porch: o.porch }); const h = H.build(); h.position.x = 7.9 * side; if (side < 0) h.rotation.y = Math.PI; up.add(h); B.box(3.5, 0.16, L + 40, mat("#9a948b", { map: "slabs", rough: 0.85 }), [6.2 * side, 0.08, 0]); B.box(0.18, 0.18, L + 40, mat("#a7a298", { rough: 0.8 }), [4.5 * side, 0.09, 0]); }
  up.add(B.build()); (o.cars ?? []).forEach(([x, z, c]) => up.add(at(sedan(c), [x, 0, z], x > 0 ? Math.PI : 0))); (o.lamps ?? []).forEach(([x, z]) => up.add(at(lampPost(), [x, 0, z], x > 0 ? 0 : Math.PI))); (o.trees ?? []).forEach(([x, z], i) => up.add(at(tree(i + 3), [x, 0, z])));
  g.add(up); const wet = o.wet ?? 0.8; const ground = mat("#33363a", { map: "asphalt", rough: 0.62 }).clone(); ground.transparent = true; ground.opacity = wet; ground.map = ground.map!.clone(); ground.map.repeat.set(3, (L + 40) / 3); ground.needsUpdate = true;
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(9, L + 40), ground); pl.rotation.x = -HP; pl.receiveShadow = true; pl.renderOrder = 1; g.add(pl);
  return { root: g, up, mirror: (extra: THREE.Object3D[] = []) => { const m = new THREE.Group(); [up, ...extra].forEach((x) => m.add(x.clone(true))); m.traverse((x) => { x.castShadow = false; }); m.scale.y = -1; g.add(m); return m; } };
};

// ---------------------------------------------------------------- interiors
export const deskLamp = () => { const B = new Batch(), m = mat("#1f3a2e", { rough: 0.3, metal: 0.4 }), br = mat("#a5803a", { rough: 0.3, metal: 0.9 }); B.add(new THREE.CylinderGeometry(0.09, 0.1, 0.025, 32), br, xf([0, 0.012, 0])); B.add(beam([0, 0.02, 0], [0, 0.36, 0], 0.01), br); B.add(new THREE.CylinderGeometry(0.075, 0.075, 0.3, 28, 1, true, 0, Math.PI), mat("#1f5a40", { rough: 0.25, side: THREE.DoubleSide, emissive: "#1d6b48", glow: 0.35 }), xf([0, 0.36, 0], [0, 0, HP])); B.add(new THREE.CapsuleGeometry(0.018, 0.2, 6, 12), mat("#fff", { emissive: "#ffd79a", glow: 16 }), xf([0, 0.345, 0], [0, 0, HP])); void m; return B.build(); };
export const phone = (color = "#14110f") => { const B = new Batch(), m = mat(color, { rough: 0.25 }); const s = new THREE.Shape(); s.moveTo(-0.1, 0); s.lineTo(0.1, 0); s.quadraticCurveTo(0.09, 0.03, 0.03, 0.075); s.lineTo(-0.06, 0.095); s.quadraticCurveTo(-0.1, 0.09, -0.1, 0); const g = new THREE.ExtrudeGeometry(s, { depth: 0.18, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 3 }); g.translate(0, 0, -0.09); g.rotateY(-HP); B.add(g, m); B.add(new THREE.CylinderGeometry(0.052, 0.052, 0.008, 32), mat("#d9d4c8", { rough: 0.4 }), xf([0, 0.062, 0.035], [0.62, 0, 0])); for (let i = 0; i < 10; i++) { const a = 0.6 + i * 0.52; B.add(new THREE.CylinderGeometry(0.0075, 0.0075, 0.003, 12), m, xf([Math.cos(a) * 0.037, 0.066 + Math.sin(a) * 0.037 * -0.58 + 0.001, 0.038 + Math.sin(a) * 0.037 * 0.81], [0.62, 0, 0])); }
  const h = new Batch(); h.add(new THREE.CapsuleGeometry(0.016, 0.15, 8, 14), m, xf([0, 0.02, 0], [0, 0, HP])); for (const k of [1, -1]) h.add(new THREE.CylinderGeometry(0.03, 0.026, 0.035, 20), m, xf([0.095 * k, 0, 0])); const hs = h.build(); hs.position.set(0, 0.11, -0.045); const root = new THREE.Group(); root.add(B.build(), hs); return { root, handset: hs }; };
export const table = (w: number, d: number, h: number, color = "#7a5a3e") => { const B = new Batch(), m = mat(color, { map: "wood", rough: 0.5 }); B.box(w, 0.04, d, m, [0, h - 0.02, 0]); for (const x of [1, -1]) for (const z of [1, -1]) B.box(0.06, h - 0.04, 0.06, m, [x * (w / 2 - 0.06), (h - 0.04) / 2, z * (d / 2 - 0.06)]); return B.build(); };
export const chair = (color = "#4a3424") => { const B = new Batch(), m = mat(color, { map: "wood", rough: 0.55 }); B.box(0.42, 0.04, 0.42, m, [0, 0.46, 0]); for (const x of [1, -1]) { B.box(0.035, 0.46, 0.035, m, [0.18 * x, 0.23, 0.18]); B.box(0.035, 0.98, 0.035, m, [0.18 * x, 0.49, -0.19]); } for (const y of [0.66, 0.8, 0.94]) B.box(0.34, 0.05, 0.02, m, [0, y, -0.19]); return B.build(); };
export const cabinetWall = (cols: number, rows: number, seed = 4) => { const B = new Batch(), r = rng(seed), c = ["#4d5548", "#565d50", "#474e44"], hd = mat("#a9a69c", { rough: 0.3, metal: 0.8 }), lab = mat("#d8d0bb"); const w = 0.46, h = 0.34; for (let x = 0; x < cols; x++) for (let y = 0; y < rows; y++) { const p: V3 = [(x - cols / 2 + 0.5) * w, (y + 0.5) * h, r() < 0.05 ? 0.09 : 0]; B.box(w - 0.012, h - 0.012, 0.6, mat(c[Math.floor(r() * 3)], { rough: 0.5, metal: 0.3 }), p); B.box(0.13, 0.018, 0.03, hd, [p[0], p[1] - 0.05, p[2] + 0.315]); B.box(0.12, 0.05, 0.006, lab, [p[0], p[1] + 0.055, p[2] + 0.302]); } return B.build(); };

/** a printed form drawn on canvas -> thin card mesh */
export const card = (w: number, h: number, draw: (g: CanvasRenderingContext2D, W: number, H: number) => void, px = 1024) => { const W = px, H = Math.round((px * h) / w); const t = canvasTex(W, H, (g) => draw(g, W, H), { repeat: false }); const m = new THREE.MeshStandardMaterial({ map: t, roughness: 0.85, side: THREE.DoubleSide }); const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h, 12, 12), m); o.castShadow = o.receiveShadow = true; return o; };
void lerp;

// ---------------------------------------------------------------- two forensic looks for any prop or set
/** glowing contour on black: bright where the surface turns away, dark inside, plus the hard edges as lines */
export const outline = <T extends THREE.Object3D>(root: T, color: string, power = 1, edges = true): T => {
  const m = new THREE.ShaderMaterial({ uniforms: { c: { value: new THREE.Color(color).multiplyScalar(power) } }, vertexShader: "varying vec3 n, e; void main(){ vec4 p = modelViewMatrix * vec4(position, 1.); n = normalMatrix * normal; e = -p.xyz; gl_Position = projectionMatrix * p; }", fragmentShader: "varying vec3 n, e; uniform vec3 c; void main(){ float f = 1. - abs(dot(normalize(n), normalize(e))); gl_FragColor = vec4(c * (pow(f, 2.6) * 2.4 + .035), 1.); }" });
  const line = new THREE.LineBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power * 1.5) }); const list: THREE.Mesh[] = []; root.traverse((o) => { if ((o as THREE.Mesh).isMesh) list.push(o as THREE.Mesh); });
  for (const o of list) { if ((o.material as THREE.Material).transparent) { o.visible = false; continue; } o.material = m; o.castShadow = o.receiveShadow = false; if (edges) o.add(new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 38), line)); } return root;
};
/** architect's model: everything matte white, except what the caller keeps */
export const clay = <T extends THREE.Object3D>(root: T, color = "#e9e9ea"): T => { const m = mat(color, { rough: 0.95 }); root.traverse((o) => { const k = o as THREE.Mesh; if (!k.isMesh) return; if ((k.material as THREE.Material).transparent && k.geometry.type === "ConeGeometry") k.visible = false; else { k.material = m; k.castShadow = k.receiveShadow = true; } }); return root; };
