// MythDoc: the myth-correction folklore documentary look. Public-domain paintings and museum objects shown WHOLE on a
// black ground inside cinemascope bars, a slow eased push on every picture, a museum-label caption box
// ("Title, Artist (year)"), an optional serif keyword over the picture, a title card in distressed red caps with a
// white serif subtitle, grain and vignette. One accent colour (blood red) only. Measured target:
// knowledge/style-briefs/mysteries-of-mythology.style.json (structure and look logic only, nothing copied).
import React from "react";
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as fCinzel } from "@remotion/google-fonts/Cinzel";
import { loadFont as fSerif } from "@remotion/google-fonts/CormorantGaramond";
import { EASE, clamp } from "../motion";

const CAPS = fCinzel("normal", { weights: ["700", "900"], subsets: ["latin", "latin-ext"] }).fontFamily;
const SERIF = fSerif("normal", { weights: ["500", "600", "700"], subsets: ["latin", "latin-ext"] }).fontFamily;
const INK = "#0b0b0c", BONE = "#ece6da", RED = "#ec3d45";   // lifted from #b3121b: 2.2:1 on black failed the text gate, this is ~4:1

export type MythShot =
  | { kind: "art"; at: number; dur: number; src: string; pullFrom?: number; caption?: string; keyword?: string; keywordAt?: number; push?: [number, number, number]; fit?: "contain" | "cover"; tint?: "none" | "bw" | "warm" }
  | { kind: "title"; at: number; dur: number; title: string; sub?: string; bg?: string };
export type MythCfg = { shots: MythShot[]; duration: number; audio?: string; letterbox?: number; trans?: number };

const Grain: React.FC<{ seed: number }> = ({ seed }) => (
  <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, opacity: 0.09, mixBlendMode: "screen" }}>
    <filter id={`mg${seed}`}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={seed} /><feColorMatrix type="saturate" values="0" /></filter>
    <rect width="100%" height="100%" filter={`url(#mg${seed})`} />
  </svg>
);

// Dust motes drifting through the projector light: every shot keeps some life even on a still painting.
const Dust: React.FC<{ t: number; W: number; H: number; n?: number }> = ({ t, W, H, n = 46 }) => (
  <svg width={W} height={H} style={{ position: "absolute", inset: 0, mixBlendMode: "screen" }}>
    {Array.from({ length: n }, (_, i) => { const r1 = Math.sin(i * 91.7) * 0.5 + 0.5, r2 = Math.sin(i * 47.3) * 0.5 + 0.5, r3 = Math.sin(i * 13.1) * 0.5 + 0.5;
      const x = ((r1 * W + t * (12 + 30 * r3) * (i % 2 ? 1 : -1)) % W + W) % W, y = ((r2 * H - t * (8 + 22 * r1)) % H + H) % H, tw = 0.35 + 0.65 * Math.abs(Math.sin(t * (0.6 + r3) + i));
      return <circle key={i} cx={x} cy={y} r={(0.8 + 2.4 * r3) * H / 1080} fill="#f3e6c8" opacity={0.10 + 0.32 * tw * r2} />; })}
  </svg>
);

const Art: React.FC<{ s: Extract<MythShot, { kind: "art" }>; t: number; W: number; H: number; band: number }> = ({ s, t, W, H, band }) => {
  const u = H / 1080, k = EASE.inOut(clamp(t / s.dur)), [z1, px, py] = s.push ?? [1.07, 0.5, 0.45];
  const pull = s.pullFrom ? (s.pullFrom - 1) * (1 - EASE.out(clamp(t / Math.min(3.5, s.dur)))) : 0;   // opening: start close and pull back
  const z = 1 + (z1 - 1) * k + pull, ih = H - 2 * band, drift = Math.sin(t * 0.35) * 0.012 * W;
  const filter = s.tint === "bw" ? "grayscale(1) contrast(1.05) brightness(.9)" : s.tint === "warm" ? "sepia(.25) saturate(.9) brightness(.92)" : "brightness(.94) saturate(.92)";
  const kw = s.keyword ? clamp((t - (s.keywordAt ?? 0.6)) / 0.5) : 0, cap = clamp((t - 0.35) / 0.5);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 0, right: 0, top: band, height: ih, overflow: "hidden", background: INK }}>
        <Img src={staticFile(s.src)} style={{ position: "absolute", inset: s.fit === "cover" ? 0 : `${ih * 0.04}px ${W * 0.06}px`, width: s.fit === "cover" ? "100%" : `calc(100% - ${W * 0.12}px)`, height: s.fit === "cover" ? "100%" : `calc(100% - ${ih * 0.08}px)`,
          objectFit: s.fit ?? "contain", transformOrigin: `${px * 100}% ${py * 100}%`, transform: `translateX(${drift}px) scale(${z})`, filter }} />
        <Dust t={t + s.at} W={W} H={ih} />
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,.55) 100%)" }} />
        {s.keyword && <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 132 * u, color: BONE, letterSpacing: 2 * u, opacity: kw, transform: `translateY(${(1 - EASE.out(kw)) * 18 * u}px)`,
            textShadow: `0 ${4 * u}px ${30 * u}px rgba(0,0,0,.9), 0 0 ${4 * u}px rgba(0,0,0,.8)` }}>“{s.keyword}”</div></AbsoluteFill>}
        {s.caption && <div style={{ position: "absolute", right: W * 0.035, bottom: ih * 0.05, background: "rgba(8,8,9,.86)", padding: `${8 * u}px ${16 * u}px`, opacity: cap,
          fontFamily: SERIF, fontWeight: 500, fontSize: 30 * u, color: BONE, letterSpacing: 0.3 * u }}>{s.caption}</div>}
      </div>
    </AbsoluteFill>
  );
};

const Title: React.FC<{ s: Extract<MythShot, { kind: "title" }>; t: number; W: number; H: number }> = ({ s, t, W, H }) => {
  const u = H / 1080, k = clamp(t / 0.9), k2 = clamp((t - 0.7) / 0.7), out = clamp((s.dur - t) / 0.4), z = 1.02 + 0.04 * EASE.inOut(clamp(t / s.dur));
  return (
    <AbsoluteFill style={{ background: INK, alignItems: "center", justifyContent: "center", opacity: out }}>
      {s.bg && <Img src={staticFile(s.bg)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", filter: "grayscale(.4) blur(14px) brightness(.2)", transform: `scale(${z + 0.06})` }} />}
      <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 48%, rgba(179,18,27,${0.05 * k}) 0%, rgba(0,0,0,0) 45%)` }} />
      <div style={{ textAlign: "center", transform: `scale(${z})` }}>
        <div style={{ fontFamily: CAPS, fontWeight: 900, fontSize: 150 * u, letterSpacing: 10 * u, color: RED, opacity: k, filter: "url(#myth-rough)",
          textShadow: `0 0 ${40 * u}px rgba(179,18,27,.35)`, clipPath: `inset(0 ${100 - 100 * EASE.out(k)}% 0 0)` }}>{s.title}</div>
        {s.sub && <div style={{ fontFamily: SERIF, fontWeight: 600, fontSize: 74 * u, letterSpacing: 18 * u, color: BONE, marginTop: 10 * u, opacity: k2, transform: `translateY(${(1 - EASE.out(k2)) * 14 * u}px)` }}>{s.sub}</div>}
      </div>
      <svg width="0" height="0" style={{ position: "absolute" }}><filter id="myth-rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves={3} seed={7} /><feDisplacementMap in="SourceGraphic" scale={5} /></filter></svg>
    </AbsoluteFill>
  );
};

export const MythDoc: React.FC<{ cfg: MythCfg }> = ({ cfg }) => {
  const f = useCurrentFrame(), { fps, width: W, height: H } = useVideoConfig(), t = f / fps;
  const band = Math.round(H * (cfg.letterbox ?? 0.115)), tr = cfg.trans ?? 0.5;
  const endFade = clamp((cfg.duration - t) / 0.8);
  return (
    <AbsoluteFill style={{ background: INK }}>
      {cfg.shots.map((s, i) => {
        const lt = t - s.at; if (lt < -tr || lt > s.dur + tr) return null;
        const inK = i === 0 ? 1 : clamp((lt + tr) / tr), op = Math.min(inK, 1);
        return <AbsoluteFill key={i} style={{ opacity: op, zIndex: i }}>{s.kind === "art" ? <Art s={s} t={Math.max(0, lt)} W={W} H={H} band={band} /> : <Title s={s} t={Math.max(0, lt)} W={W} H={H} />}</AbsoluteFill>;
      })}
      <AbsoluteFill style={{ zIndex: 900, pointerEvents: "none" }}><Grain seed={(f % 6) + 1} /></AbsoluteFill>
      <AbsoluteFill style={{ zIndex: 950, background: "#000", opacity: 1 - endFade }} />
      {cfg.audio && <Audio src={staticFile(cfg.audio)} />}
    </AbsoluteFill>
  );
};

export const DEMO_MYTH: MythCfg = { duration: 6, shots: [{ kind: "title", at: 0, dur: 6, title: "AL KARISI", sub: "ALBASTI" }] };
