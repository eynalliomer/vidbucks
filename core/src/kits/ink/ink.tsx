// ink.tsx - hand-inked cartoon-cel primitives drawn in code: a dip-pen ink stroke as a filled variable-width polygon
// (Catmull-Rom smoothing, pressure swell, tapered ends, slight wobble), wobbly hand-cut fills, tick/dash textures,
// caricature heads with expressions (neutral, blink, smug, shock, anger), hands, and the old-cartoon finish.
// Every part takes a seed so it redraws identically on every frame; only what is animated moves.
import React from "react";

export const INK = "#170b08", FINE = "#4d140a";
export type P = [number, number];

export function rng(seed: number) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 100000) / 100000; }; }

function catmull(pts: P[], seg = 6): P[] {
  if (pts.length < 3) return pts;
  const out: P[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    for (let k = 0; k < seg; k++) {
      const t = k / seg, t2 = t * t, t3 = t2 * t;
      out.push([0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)]);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

/** a dip-pen stroke: width swells in the middle, tapers to points, wobbles slightly; returns an SVG path of the outline */
export function inkPath(pts: P[], w = 4, seed = 1, closed = false): string {
  const r = rng(seed), src = closed ? [...pts, pts[0], pts[1]] : pts, c = catmull(src);
  const L: P[] = [], R: P[] = [], n = c.length;
  for (let i = 0; i < n; i++) {
    const a = c[Math.max(0, i - 1)], b = c[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1;
    const u = i / (n - 1), press = closed ? 0.75 + 0.35 * Math.sin(u * Math.PI * 3 + seed) : Math.sin(Math.PI * Math.min(1, Math.max(0, u))) ** 0.6;
    const hw = (w / 2) * (0.25 + 0.95 * press) * (0.85 + 0.3 * r()), wob = (r() - 0.5) * w * 0.25;
    const nx = -dy / len, ny = dx / len;
    L.push([c[i][0] + nx * (hw + wob), c[i][1] + ny * (hw + wob)]); R.push([c[i][0] - nx * (hw - wob), c[i][1] - ny * (hw - wob)]);
  }
  const f = (p: P) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
  return `M${L.map(f).join("L")}L${R.reverse().map(f).join("L")}Z`;
}
export const Ink: React.FC<{ pts: P[]; w?: number; seed?: number; fine?: boolean; closed?: boolean }> = ({ pts, w = 4, seed = 1, fine, closed }) =>
  <path d={inkPath(pts, w, seed, closed)} fill={fine ? FINE : INK} opacity={fine ? 0.75 : 1} />;

/** a closed wobbly outline through points (hand-cut fill) */
export function blobPts(cx: number, cy: number, rx: number, ry: number, seed = 1, n = 14, wob = 0.06, squash: (a: number) => number = () => 1): P[] {
  const r = rng(seed), out: P[] = [];
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, k = (1 + (r() - 0.5) * wob * 2) * squash(a); out.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); }
  return out;
}
export const smooth = (pts: P[], closed = true) => { const c = catmull(closed ? [...pts, pts[0], pts[1], pts[2]] : pts); const s = closed ? c.slice(6, c.length - 6) : c; return "M" + s.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("L") + (closed ? "Z" : ""); };
/** filled shape with an ink outline */
export const Shape: React.FC<{ pts: P[]; fill: string; w?: number; seed?: number; line?: boolean }> = ({ pts, fill, w = 4, seed = 1, line = true }) =>
  <g><path d={smooth(pts)} fill={fill} />{line && <Ink pts={pts} w={w} seed={seed} closed />}</g>;

/** short ticks and dots for skin, fur, wood: never long hatching */
export const Ticks: React.FC<{ x: number; y: number; w: number; h: number; n?: number; seed?: number; len?: number; ang?: number; fine?: boolean }> = ({ x, y, w, h, n = 20, seed = 3, len = 8, ang = 0.6, fine = true }) => {
  const r = rng(seed);
  return <g>{Array.from({ length: n }, (_, i) => { const px = x + r() * w, py = y + r() * h, a = ang + (r() - 0.5) * 0.6, l = len * (0.6 + r() * 0.6);
    return <Ink key={i} pts={[[px, py], [px + Math.cos(a) * l, py + Math.sin(a) * l]]} w={2.2} seed={seed * 31 + i} fine={fine} />; })}</g>;
};
export const DashRows: React.FC<{ x: number; y: number; w: number; h: number; rows?: number; seed?: number; color?: string }> = ({ x, y, w, h, rows = 5, seed = 5 }) => {
  const r = rng(seed);
  return <g>{Array.from({ length: rows }, (_, j) => Array.from({ length: Math.round(w / 22) }, (_, i) => { const px = x + i * 22 + r() * 6, py = y + (j + 0.5) * (h / rows) + (r() - 0.5) * 4;
    return <Ink key={`${j}-${i}`} pts={[[px, py], [px + 9, py + 1]]} w={2.4} seed={seed + j * 50 + i} fine />; }))}</g>;
};
export const Plaid: React.FC<{ clip: string; x: number; y: number; w: number; h: number; c1: string; c2: string; step?: number }> = ({ clip, x, y, w, h, c1, c2, step = 34 }) => (
  <g clipPath={`url(#${clip})`}>{Array.from({ length: Math.ceil(w / step) + 1 }, (_, i) => <rect key={`v${i}`} x={x + i * step} y={y} width={step * 0.35} height={h} fill={c1} opacity={0.55} />)}
    {Array.from({ length: Math.ceil(h / step) + 1 }, (_, i) => <rect key={`h${i}`} x={x} y={y + i * step} width={w} height={step * 0.35} fill={c2} opacity={0.45} />)}</g>);

export type Expr = "neutral" | "blink" | "smug" | "shock" | "anger";
export type Pal = { skin: string; skinDark: string; skinLight: string; blue: string; pale: string; gold: string; red: string; green: string };

/** eye with a hooded lid, lilac white and a thick lash line */
const Eye: React.FC<{ x: number; y: number; s: number; e: Expr; seed: number; look?: number; pal: Pal }> = ({ x, y, s, e, seed, look = 0, pal }) => {
  if (e === "blink") return <Ink pts={[[x - 16 * s, y], [x, y + 5 * s], [x + 16 * s, y]]} w={5 * s} seed={seed} />;
  if (e === "shock") return <g><ellipse cx={x} cy={y} rx={20 * s} ry={22 * s} fill={pal.pale} /><Ink pts={blobPts(x, y, 20 * s, 22 * s, seed, 12, 0.04)} w={4 * s} seed={seed} closed /><circle cx={x + look * 4} cy={y} r={2.6 * s} fill={INK} /></g>;
  const lid = e === "anger" ? 0.55 : e === "smug" ? 0.5 : 0.35;
  return <g><ellipse cx={x} cy={y} rx={14 * s} ry={9 * s} fill={pal.pale} /><circle cx={x + look * 5 * s} cy={y + 1 * s} r={(e === "anger" ? 3 : 4.2) * s} fill={INK} />
    <path d={`M${x - 16 * s},${y - 9 * s + lid * 18 * s} Q${x},${y - 14 * s + lid * 14 * s} ${x + 16 * s},${y - 9 * s + lid * 18 * s} L${x + 16 * s},${y - 16 * s} L${x - 16 * s},${y - 16 * s}Z`} fill={pal.skinDark} />
    <Ink pts={[[x - 17 * s, y - 8 * s + lid * 18 * s], [x, y - 12 * s + lid * 14 * s], [x + 17 * s, y - 8 * s + lid * 18 * s]]} w={5.5 * s} seed={seed} />
    <Ink pts={[[x - 13 * s, y + 13 * s], [x, y + 15 * s], [x + 12 * s, y + 12 * s]]} w={2.5 * s} seed={seed + 3} fine /></g>;
};
/** open or closed mouth; a dropped jaw shows lip rim, dark interior, tongue and teeth one by one */
const Mouth: React.FC<{ x: number; y: number; s: number; e: Expr; open: number; seed: number; pal: Pal; gold?: boolean }> = ({ x, y, s, e, open, seed, pal, gold }) => {
  if (open < 0.08) {
    const k = e === "smug" ? 1 : e === "anger" ? -0.6 : 0.15;
    return <Ink pts={[[x - 34 * s, y - k * 8 * s], [x, y + k * 6 * s], [x + 34 * s, y - k * 12 * s]]} w={5 * s} seed={seed} />;
  }
  const h = 60 * s * open, w = 40 * s;
  return <g><path d={smooth(blobPts(x, y + h * 0.4, w, h * 0.55, seed, 12, 0.05))} fill="#3a0d0a" />
    <ellipse cx={x} cy={y + h * 0.75} rx={w * 0.55} ry={h * 0.18} fill="#c4505a" />
    {Array.from({ length: 6 }, (_, i) => <rect key={i} x={x - w * 0.62 + i * w * 0.21} y={y - h * 0.12} width={w * 0.18} height={10 * s} rx={2 * s} fill={gold && i === 2 ? pal.gold : "#f3ead2"} stroke={INK} strokeWidth={1.4 * s} />)}
    <Ink pts={blobPts(x, y + h * 0.4, w, h * 0.55, seed, 12, 0.05)} w={5 * s} seed={seed} closed /></g>;
};
export type HeadSpec = { w: number; h: number; jowl: number; nose: "bulb" | "long" | "button"; hair: "bald" | "cap" | "chef" | "mop"; stache?: "walrus" | "pencil"; hairColor: string; seed: number; gold?: boolean };
/** a caricature head: big lumpy mass, small features crowded in the middle; jaw drops with `open` */
export const Head: React.FC<{ x: number; y: number; s?: number; spec: HeadSpec; e: Expr; open?: number; look?: number; pal: Pal; tilt?: number }> = ({ x, y, s = 1, spec, e, open = 0, look = 0, pal, tilt = 0 }) => {
  const W = spec.w * s, Hh = spec.h * s, jaw = open * 50 * s, sd = spec.seed;
  const skull = blobPts(0, 0, W, Hh, sd, 16, 0.05, (a) => (Math.sin(a) > 0 ? 1 + spec.jowl * Math.sin(a) ** 2 : 1)).map(([px, py]) => [px, py > Hh * 0.2 ? py + jaw * ((py - Hh * 0.2) / Hh) : py] as P);
  const brow = e === "anger" ? 10 * s : e === "shock" ? -16 * s : 0;
  return <g transform={`translate(${x} ${y}) rotate(${tilt})`}>
    <Shape pts={skull} fill={pal.skin} w={5 * s} seed={sd} />
    <path d={smooth(blobPts(-W * 0.45, Hh * 0.35 + jaw * 0.5, W * 0.35, Hh * 0.28, sd + 9))} fill={pal.skinDark} opacity={0.55} />
    <ellipse cx={W * 0.35} cy={-Hh * 0.45} rx={W * 0.22} ry={Hh * 0.12} fill={pal.skinLight} opacity={0.6} />
    <Ticks x={-W * 0.6} y={Hh * 0.05} w={W * 1.2} h={Hh * 0.5 + jaw} n={16} seed={sd + 4} len={7 * s} />
    {spec.jowl > 0.1 && <><Ink pts={[[-W * 0.55, Hh * 0.1], [-W * 0.62, Hh * 0.45 + jaw], [-W * 0.4, Hh * 0.75 + jaw]]} w={3 * s} seed={sd + 5} fine /><Ink pts={[[W * 0.55, Hh * 0.1], [W * 0.62, Hh * 0.45 + jaw], [W * 0.4, Hh * 0.75 + jaw]]} w={3 * s} seed={sd + 6} fine /></>}
    {spec.hair === "bald" && <><Shape pts={blobPts(-W * 0.92, -Hh * 0.15, W * 0.18, Hh * 0.22, sd + 11)} fill={spec.hairColor} w={3 * s} seed={sd + 11} /><Shape pts={blobPts(W * 0.92, -Hh * 0.15, W * 0.18, Hh * 0.22, sd + 12)} fill={spec.hairColor} w={3 * s} seed={sd + 12} /></>}
    {spec.hair === "cap" && <Shape pts={[[-W * 1.05, -Hh * 0.35], [-W * 0.7, -Hh * 1.15], [W * 0.6, -Hh * 1.2], [W * 1.25, -Hh * 0.4], [W * 0.2, -Hh * 0.45]]} fill={spec.hairColor} w={5 * s} seed={sd + 13} />}
    {spec.hair === "chef" && <Shape pts={[[-W * 0.75, -Hh * 0.55], [-W * 0.95, -Hh * 1.9], [-W * 0.3, -Hh * 2.3], [W * 0.4, -Hh * 2.2], [W * 0.95, -Hh * 1.8], [W * 0.75, -Hh * 0.55]]} fill="#f6f0e2" w={5 * s} seed={sd + 14} />}
    {spec.hair === "mop" && <Shape pts={blobPts(0, -Hh * 0.75, W * 1.02, Hh * 0.45, sd + 15, 18, 0.12)} fill={spec.hairColor} w={4 * s} seed={sd + 15} />}
    <path d={`M${-W * 0.62},${-Hh * 0.28 + brow} Q${-W * 0.35},${-Hh * 0.4 + brow * 1.4} ${-W * 0.1},${-Hh * 0.24 + brow * 0.2}`} stroke={INK} strokeWidth={7 * s} fill="none" strokeLinecap="round" />
    <path d={`M${W * 0.1},${-Hh * 0.24 + brow * 0.2} Q${W * 0.35},${-Hh * 0.4 + brow * 1.4} ${W * 0.62},${-Hh * 0.28 + brow}`} stroke={INK} strokeWidth={7 * s} fill="none" strokeLinecap="round" />
    <Eye x={-W * 0.33} y={-Hh * 0.08} s={s} e={e} seed={sd + 20} look={look} pal={pal} /><Eye x={W * 0.33} y={-Hh * 0.08} s={s} e={e} seed={sd + 21} look={look} pal={pal} />
    {spec.nose === "bulb" && <Shape pts={blobPts(0, Hh * 0.15, W * 0.2, Hh * 0.16, sd + 22)} fill={pal.red} w={4.5 * s} seed={sd + 22} />}
    {spec.nose === "long" && <Shape pts={[[-W * 0.06, -Hh * 0.05], [W * 0.5, Hh * 0.28], [W * 0.48, Hh * 0.36], [-W * 0.08, Hh * 0.3]]} fill={pal.skinDark} w={4.5 * s} seed={sd + 23} />}
    {spec.nose === "button" && <Shape pts={blobPts(0, Hh * 0.12, W * 0.1, Hh * 0.08, sd + 24)} fill={pal.skinDark} w={3.5 * s} seed={sd + 24} />}
    <Mouth x={0} y={Hh * 0.42 + jaw * 0.3} s={s} e={e} open={open} seed={sd + 25} pal={pal} gold={spec.gold} />
    {spec.stache === "walrus" && <Shape pts={[[-W * 0.58, Hh * 0.5 - (open > 0.3 ? 18 * s : 0)], [-W * 0.3, Hh * 0.22], [0, Hh * 0.3], [W * 0.3, Hh * 0.22], [W * 0.58, Hh * 0.5 - (open > 0.3 ? 18 * s : 0)], [0, Hh * 0.4 - (open > 0.3 ? 18 * s : 0)]]} fill={spec.hairColor} w={4 * s} seed={sd + 26} />}
    {spec.stache === "pencil" && <Ink pts={[[-W * 0.35, Hh * 0.33], [0, Hh * 0.3], [W * 0.35, Hh * 0.33]]} w={5 * s} seed={sd + 27} />}
  </g>;
};
/** a hand: padded fingers, knuckle ticks, short dark nails */
export const Hand: React.FC<{ x: number; y: number; s?: number; rot?: number; pal: Pal; shade?: boolean; seed?: number; pinch?: boolean }> = ({ x, y, s = 1, rot = 0, pal, shade, seed = 70, pinch }) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <Shape pts={blobPts(0, 0, 46, 40, seed)} fill={shade ? pal.skinDark : pal.skin} w={4.5} seed={seed} />
    {[0, 1, 2, 3].map((i) => { const fx = -30 + i * 20, len = pinch && i < 2 ? 30 : 46;
      return <g key={i}><Shape pts={[[fx - 9, -20], [fx - 10, -20 - len], [fx + 1, -26 - len], [fx + 9, -20 - len], [fx + 8, -20]]} fill={shade ? pal.skinDark : pal.skin} w={4} seed={seed + i * 3} />
        <rect x={fx - 5} y={-22 - len} width={10} height={7} rx={3} fill="#5a2a22" /><Ink pts={[[fx - 6, -40], [fx + 4, -41]]} w={2.4} seed={seed + i * 7} fine /></g>; })}
    <Shape pts={[[30, -5], [62, -30], [70, -22], [40, 10]]} fill={shade ? pal.skinDark : pal.skin} w={4} seed={seed + 40} />
  </g>);

/** old-cartoon finish, applied to the whole composed frame */
export const FinishDefs: React.FC<{ id: string; seed: number }> = ({ id, seed }) => (
  <defs>
    <filter id={`soft-${id}`} x="0" y="0" width="100%" height="100%">
      <feGaussianBlur stdDeviation="0.8" result="b" />
      <feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r" /><feOffset in="r" dx="2" dy="0" result="ro" />
      <feColorMatrix in="b" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="g" />
      <feColorMatrix in="b" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="bl" /><feOffset in="bl" dx="-2" dy="0" result="bo" />
      <feBlend in="ro" in2="g" mode="screen" result="rg" /><feBlend in="rg" in2="bo" mode="screen" />
    </filter>
    <filter id={`grain-${id}`}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={seed} /><feColorMatrix type="saturate" values="0" /><feComponentTransfer><feFuncA type="linear" slope="0.09" /></feComponentTransfer></filter>
    <filter id={`mottle-${id}`}><feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="2" seed={seed % 4} /><feColorMatrix type="saturate" values="0" /><feComponentTransfer><feFuncA type="linear" slope="0.06" /></feComponentTransfer></filter>
    <radialGradient id={`vig-${id}`} cx="50%" cy="50%" r="75%"><stop offset="0.6" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#1a0a05" stopOpacity="0.55" /></radialGradient>
  </defs>);
