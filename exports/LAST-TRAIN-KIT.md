# LAST TRAIN kit: hareketli çizgi roman hayatta kalma videosu (Remotion)

Bu dosya tek başına yeter. Başka bir bilgisayara at, oradaki yapay zekâ asistanına (Claude Code vb.) şunu söyle:
**"Bu md dosyasındaki talimatları uygula, projeyi kur ve videoyu üret."**

Sonuç: `out/last-train.mp4`. 65 saniyelik, 1920x1080, 30 fps bir video. Sarı bereli karakter trende uyukluyor, uyarıyla irkiliyor, istasyona koşuyor, flaştan kaçıyor, sütunun arkasına atlıyor; sarsıntıdan sonra kırmızı ışıkta kalkıyor. Seslendirme, kelimeye bağlı ses efektleri, müzik ve -16 LUFS miks dahil.

---

## AI agent instructions (follow in order)

1. **Extract the files.** Save the extractor below as `extract.py` next to this md, then run:
   `python3 extract.py LAST-TRAIN-KIT.md last-train-kit`.
   It writes every `### FILE:` block of this document into `last-train-kit/` (paths are relative to that folder).
2. **Install what is missing:** `cd last-train-kit && ./setup.sh`.
   It needs Node 18+, ffmpeg, Python 3.10-3.12 and espeak-ng; on macOS it installs them with Homebrew, on Debian/Ubuntu with apt, and stops with a message anywhere else. Then it runs `npm install` (Remotion 4.0.532, React 19), creates `.venv` with kokoro, faster-whisper, soundfile and numpy, and type-checks. The first voice run downloads the Kokoro and Whisper "small" models (about 0.5 GB, one time).
3. **Build:** `./make.sh`. It runs voice + timing, then cues, effects, music, mix, render and mux, and writes `out/last-train.mp4`. Expect a few minutes for the render. Another Kokoro voice: `VOICE=am_adam ./make.sh`.
4. **Preview / edit:** `npm run studio` opens Remotion Studio (composition `Bunker-demo`).
5. **To change the story:** edit `script.txt` (one paragraph = one line of narration, keep 11 paragraphs or adjust the scene code), then run `./make.sh` again. Every picture and sound event is pinned to a word index of a line (`W(line, wordIndex)` in `src/BunkerDemo.tsx`, the same indexes in `tools/cues.py`). If you change wording, re-check those indexes against the printed timing.
6. **Check:** look at stills before a full render, e.g. `npx remotion still src/index.ts Bunker-demo out/f.png --frame 960 --scale 0.4`.

If a step fails, fix the cause (missing tool, Python version, model download) and re-run that step; every script is safe to re-run.

### Extractor (`extract.py`)
````python
import pathlib, re, sys
md = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "last-train-kit")
for path, body in re.findall(r"^### FILE: (\S+)\n````[a-z]*\n(.*?)\n````$", md, flags=re.S | re.M):
    p = out / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(body + "\n", encoding="utf-8")
    if path.endswith((".sh", ".py")): p.chmod(0o755)
    print("wrote", p)
````

---

## Ne nedir (araçlar ve dosyalar)

| Parça | Ne işe yarar |
|---|---|
| Remotion 4.0.532 + React 19 | Videoyu kodla çizer ve render eder (`src/`) |
| `src/rig.ts` | Karakter iskeleti: açılarla kol/bacak hesaplar (FK), hazır pozlar, yürüme ve koşma döngüsü |
| `src/Hero.tsx` | Karakter: büyük kafa, sarı bere, yeşil ceket, eldivenli eller; göz/kaş/ağız ifadeleri, göz kırpma, bakış, ter, telefon ışığı. Ek pozlar: uyuklama, irkilme, telefon, kapanma, kalkma |
| `src/Sets.tsx` | Kodla çizilmiş setler: gece treni (akan şehir ışıkları, kayan kapılar, LED saat), metro istasyonu (karo duvar, tünel flaşı, lambalar, çatlaklar, karanlık/kırmızı ışık), yer altı kesiti, telefon uyarısı, patlama dalgası diyagramı, toz |
| `src/ink.tsx` | Çizgi roman dili: palet, el çizimi titreşimi ("boil" filtresi), kağıt dokusu, vinyet, sarı başlık kartları, ses yazıları (Bangers ve Permanent Marker fontları) |
| `src/BunkerDemo.tsx` | Zaman çizelgesi: 11 sahne, kamera hareketleri, sarsıntı; her olay seslendirmenin bir kelimesine bağlı |
| `tools/voice.py` | Kokoro TTS (Apache-2.0) seslendirme ve faster-whisper ile kelime zamanları (`public/timing.json`) |
| `tools/cues.py` | 96 ses efektini aynı kelimelere bağlar (`cues.json`) |
| `tools/sfx_synth.py` | Tüm efektleri sentezler (örnek dosya yok, lisans gerekmez) |
| `tools/make_pulse_track.py` | Tam BPM'de karanlık müzik zemini sentezler |
| `tools/mix_film.py` | Ses + efekt + müziği karıştırır: sese sıkıştırma, müzikte ses altına çekme (ducking), iki geçişli loudnorm ile -16 LUFS |
| `script.txt`, `NOTES.md` | Özgün senaryo ve her bilginin kaynağı |

Notlar:
- Görseller tamamen kodla çizildi; AI görsel ya da başkasının videosu kullanılmadı. Fontlar Google Fonts'tan (OFL), ses Kokoro (Apache-2.0).
- Rakamlar (normallik yanılgısı, flaş körlüğü, ses hızıyla ~1 km/3 sn) `NOTES.md`'deki kaynaklarla doğrulandı.
- Ekteki `public/timing.json` hazır geldiği için Studio, ses üretilmeden de açılır. `make.sh` bu dosyayı yeniden yazar.

---

## Files


### FILE: package.json
````json
{
  "name": "last-train-kit",
  "version": "1.0.0",
  "private": true,
  "description": "Animated comic survival short (Remotion): rigged character, code-drawn sets, word-timed events",
  "dependencies": {
    "@remotion/cli": "4.0.532",
    "@remotion/google-fonts": "4.0.532",
    "react": "19.2.3",
    "react-dom": "19.2.3",
    "remotion": "4.0.532"
  },
  "devDependencies": { "@types/react": "19.2.7", "typescript": "5.9.3" },
  "scripts": { "studio": "remotion studio", "check": "tsc --noEmit" }
}
````

### FILE: tsconfig.json
````json
{
  "compilerOptions": {
    "target": "ES2018", "module": "Preserve", "moduleResolution": "Bundler", "jsx": "react-jsx", "strict": true, "noEmit": true,
    "lib": ["es2015", "dom"], "esModuleInterop": true, "skipLibCheck": true, "resolveJsonModule": true, "noUnusedLocals": true
  },
  "exclude": ["remotion.config.ts"]
}
````

### FILE: remotion.config.ts
````ts
import { Config } from "@remotion/cli/config";
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
````

### FILE: setup.sh
````bash
#!/usr/bin/env bash
# Installs whatever is missing for the Last Train kit (macOS with Homebrew, or Debian/Ubuntu with apt). Safe to re-run.
set -e
cd "$(dirname "$0")"
need() { command -v "$1" >/dev/null 2>&1; }
if ! need node || ! need ffmpeg || ! need python3; then
  if need brew; then brew install node ffmpeg python@3.12 espeak-ng
  elif need apt-get; then sudo apt-get update && sudo apt-get install -y nodejs npm ffmpeg python3 python3-venv python3-pip espeak-ng
  else echo "Install Node 18+, ffmpeg, Python 3.10-3.12 and espeak-ng by hand, then re-run."; exit 1; fi
fi
need espeak-ng || { need brew && brew install espeak-ng || true; }
node -e 'process.exit(+process.versions.node.split(".")[0] < 18)' || { echo "Node 18+ needed"; exit 1; }
npm install
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install "kokoro>=0.9" soundfile numpy faster-whisper
python - <<'PY'
import kokoro, faster_whisper, soundfile, numpy; print("python ok")
PY
npx tsc --noEmit && echo "SETUP OK"
````

### FILE: make.sh
````bash
#!/usr/bin/env bash
# Full build: voice + timing -> sound effects -> music -> mix -> picture -> final mp4 (out/last-train.mp4)
set -e
cd "$(dirname "$0")"
. .venv/bin/activate
mkdir -p out
python tools/voice.py ${VOICE:-am_michael}
python tools/cues.py
D=$(python -c 'import json;print(json.load(open("public/timing.json"))["duration"])')
python tools/sfx_synth.py --cues cues.json --duration "$D" --out out/sfx.wav
python tools/make_pulse_track.py --bpm 66 --dur "$D" --mood dark --out out/music.wav
python tools/mix_film.py --voice public/narration.wav --sfx out/sfx.wav --music out/music.wav --out out/mix.m4a --lead 0.3 --lufs -16 --music-db -16 --sfx-db -7
npx tsc --noEmit
npx remotion render src/index.ts Bunker-demo out/video.mp4 --codec h264 --crf 18 --concurrency=4
ffmpeg -v error -y -i out/video.mp4 -i out/mix.m4a -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/last-train.mp4
echo "DONE -> out/last-train.mp4"
````

### FILE: script.txt
````text
It's eleven fifty two on a Friday night. You're on the last train home, half asleep against the window.

Then every phone in the carriage lights up at once.

Emergency alert. Take shelter now. This is not a drill.

Nobody moves. There's a name for that. Normalcy bias. Your brain keeps insisting everything is fine.

You break the spell first. The doors slide open, and you run.

Down is good. The more concrete and earth above you, the better your odds.

Then the tunnel behind you turns white. Don't look back. A flash like that can burn your eyes from miles away.

Light arrives first. The blast wave follows at about the speed of sound. Roughly one kilometre every three seconds.

You count. Nine. Eight. You dive behind a pillar and cover your head.

The whole station shakes. Dust pours from the ceiling. The lights die, then flicker back in a dull red.

You're alive. And surviving the blast was the easy part.
````

### FILE: NOTES.md
````markdown
# bunker (60 s animated demo for the survival-serial study)
Original script; premise genre borrowed, no lines or details from the studied channel.
Facts and sources (checked 2026-11-14):
- Normalcy bias: Wikipedia "Normalcy bias" ("a cognitive bias which leads people to disbelieve or minimize threat warnings").
- Flash can burn the eyes from far away: Wikipedia "Flash blindness" (1 Mt: flash blindness up to 21 km on a clear day; high intensity gives a permanent retinal burn).
- Blast wave travels at roughly the speed of sound, ~343 m/s = about 1 km per 3 s (rounded; near the fireball it is faster, so this is a lower bound and said as "roughly").
- "Down is good": FEMA / Ready.gov nuclear guidance: go to a basement or the middle of a large building; more mass between you and the outside means more protection.
Voice: Kokoro (Apache-2.0) am_michael. Art: drawn in code (no AI images; credit balance was 0).
````

### FILE: src/index.ts
````ts
import { registerRoot } from "remotion";
import { Root } from "./Root";
registerRoot(Root);
````

### FILE: src/Root.tsx
````tsx
import React from "react";
import { Composition } from "remotion";
import { BunkerDemo, BUNKER_DURATION } from "./BunkerDemo";
export const Root: React.FC = () => (
  <Composition id="Bunker-demo" component={BunkerDemo} width={1920} height={1080} fps={30} durationInFrames={Math.round(BUNKER_DURATION * 30)} />
);
````

### FILE: src/rig.ts
````ts
// FK rig used by the hero: angles in degrees from straight down, positive toward +x, absolute per segment.
// Angles in degrees from "straight down", positive toward +x (facing direction).
export type Pose = { torso: number; lArm: [number, number]; rArm: [number, number]; lLeg: [number, number]; rLeg: [number, number]; drop?: number };
const L = { torso: 112, upper: 60, fore: 56, thigh: 80, shin: 78, head: 38 };
const d2r = (a: number) => (a * Math.PI) / 180;
const vec = (a: number, len: number) => ({ x: Math.sin(d2r(a)) * len, y: Math.cos(d2r(a)) * len });
const add = (p: { x: number; y: number }, q: { x: number; y: number }) => ({ x: p.x + q.x, y: p.y + q.y });

export const POSES: Record<string, Pose> = {
  idle: { torso: 0, lArm: [-14, -8], rArm: [14, 8], lLeg: [-7, -3], rLeg: [7, 3] },
  talk: { torso: 2, lArm: [-14, -8], rArm: [48, 100], lLeg: [-7, -3], rLeg: [7, 3] },
  point: { torso: 3, lArm: [-14, -8], rArm: [84, 88], lLeg: [-7, -3], rLeg: [7, 3] },
  pointup: { torso: 0, lArm: [-14, -8], rArm: [150, 168], lLeg: [-7, -3], rLeg: [7, 3] },
  think: { torso: 2, lArm: [-14, -8], rArm: [10, 172], lLeg: [-7, -3], rLeg: [7, 3] },
  cheer: { torso: 0, lArm: [-150, -168], rArm: [150, 168], lLeg: [-14, -8], rLeg: [14, 8] },
  shrug: { torso: 0, lArm: [-52, -105], rArm: [52, 105], lLeg: [-7, -3], rLeg: [7, 3] },
  tired: { torso: 12, lArm: [-4, -4], rArm: [4, 4], lLeg: [-5, -2], rLeg: [5, 2] },
  hold: { torso: 2, lArm: [38, 128], rArm: [52, 132], lLeg: [-7, -3], rLeg: [7, 3] },
  write: { torso: 8, lArm: [30, 100], rArm: [58, 96], lLeg: [-7, -3], rLeg: [7, 3] },
  stop: { torso: 0, lArm: [-14, -8], rArm: [96, 176], lLeg: [-7, -3], rLeg: [7, 3] },
  wave: { torso: 0, lArm: [-14, -8], rArm: [150, 150], lLeg: [-7, -3], rLeg: [7, 3] },
  sit: { torso: 4, lArm: [30, 100], rArm: [40, 100], lLeg: [84, 4], rLeg: [88, 6] },
  lean: { torso: 18, lArm: [-14, -8], rArm: [40, 120], lLeg: [-7, -3], rLeg: [7, 3] },
  // acting poses (v4)
  fist: { torso: -2, lArm: [-18, -10], rArm: [118, 150], lLeg: [-12, -6], rLeg: [12, 6] },
  slump: { torso: -30, lArm: [-40, -10], rArm: [70, 160], lLeg: [80, 8], rLeg: [86, 10] },
  hug: { torso: 18, lArm: [52, -20], rArm: [62, -12], lLeg: [128, 12], rLeg: [136, 16], drop: 132 },
  kneel: { torso: 12, lArm: [-10, -4], rArm: [20, 30], lLeg: [82, 2], rLeg: [4, -88], drop: 76 },
  lace: { torso: 38, lArm: [62, 20], rArm: [74, 28], lLeg: [84, 4], rLeg: [4, -88], drop: 76 },
  collapse: { torso: 34, lArm: [26, 6], rArm: [34, 10], lLeg: [8, -86], rLeg: [14, -84], drop: 78 },
  slouch: { torso: 16, lArm: [-2, 4], rArm: [6, 10], lLeg: [-4, -2], rLeg: [4, 2] },
  ready: { torso: 20, lArm: [-40, 50], rArm: [40, 120], lLeg: [-24, -20], rLeg: [26, 10] },
  stretch: { torso: -4, lArm: [-138, -158], rArm: [138, 158], lLeg: [-10, -4], rLeg: [10, 4] },
};

const walkPose = (ph: number): Pose => {
  const s = Math.sin(ph);
  return { torso: 4, lArm: [-s * 28, -s * 28 + 12], rArm: [s * 28, s * 28 + 12], lLeg: [s * 30, s * 30 - 14 - Math.max(0, Math.cos(ph)) * 18], rLeg: [-s * 30, -s * 30 - 14 - Math.max(0, -Math.cos(ph)) * 18] };
};
const runPose = (ph: number): Pose => {
  const s = Math.sin(ph), c = Math.cos(ph);
  const leg = (k: number): [number, number] => { const th = k * s * 46 + 8; const bend = 22 + Math.max(0, -k * c) * 78; return [th, th - bend]; };
  return { torso: 16 + Math.sin(ph * 2) * 1.5, lArm: [-s * 58 + 6, -s * 58 + 96], rArm: [s * 58 + 6, s * 58 + 96], lLeg: leg(1), rLeg: leg(-1) };
};
export const lerpPose = (a: Pose, b: Pose, t: number): Pose => {
  const m = (x: number, y: number) => x + (y - x) * t;
  const m2 = (x: [number, number], y: [number, number]): [number, number] => [m(x[0], y[0]), m(x[1], y[1])];
  return { torso: m(a.torso, b.torso), lArm: m2(a.lArm, b.lArm), rArm: m2(a.rArm, b.rArm), lLeg: m2(a.lLeg, b.lLeg), rLeg: m2(a.rLeg, b.rLeg), drop: m(a.drop ?? 0, b.drop ?? 0) };
};
export const getPose = (name: string, f: number, anim?: string): Pose => {
  if (name === "walk") return walkPose(f * 0.34);
  if (name === "run") return runPose(f * 0.46);
  if (name === "jog") return runPose(f * 0.36);
  const base = POSES[name] ?? POSES.idle;
  const p: Pose = { ...base, lArm: [...base.lArm], rArm: [...base.rArm] };
  const t = f / 30;
  if (anim === "wave" || name === "wave") p.rArm = [150 + Math.sin(t * 9) * 12, 150 + Math.sin(t * 9 + 1) * 34];
  else if (anim === "bob") { p.torso += Math.sin(t * 3) * 1.6; p.lArm = [p.lArm[0] + Math.sin(t * 2.2) * 2, p.lArm[1] + Math.sin(t * 2.2) * 3]; p.rArm = [p.rArm[0] - Math.sin(t * 2.2) * 2, p.rArm[1] - Math.sin(t * 2.2) * 3]; }
  else if (anim === "talk") p.rArm = [base.rArm[0] + Math.sin(t * 5) * 8, base.rArm[1] + Math.sin(t * 5 + 1) * 14];
  else if (anim === "nod") p.torso += Math.sin(t * 4) * 3;
  else if (anim === "shake") p.torso += Math.sin(t * 22) * 2;
  return p;
};

export const joints = (p: Pose) => {
  const hip = { x: 0, y: 0 };
  const sh = { x: Math.sin(d2r(p.torso)) * L.torso, y: -Math.cos(d2r(p.torso)) * L.torso };
  const lElbow = add(sh, vec(p.lArm[0], L.upper)); const lHand = add(lElbow, vec(p.lArm[1], L.fore));
  const rElbow = add(sh, vec(p.rArm[0], L.upper)); const rHand = add(rElbow, vec(p.rArm[1], L.fore));
  const lKnee = add(hip, vec(p.lLeg[0], L.thigh)); const lFoot = add(lKnee, vec(p.lLeg[1], L.shin));
  const rKnee = add(hip, vec(p.rLeg[0], L.thigh)); const rFoot = add(rKnee, vec(p.rLeg[1], L.shin));
  const head = add(sh, { x: Math.sin(d2r(p.torso)) * (L.head + 6), y: -Math.cos(d2r(p.torso)) * (L.head + 6) });
  return { hip, sh, lElbow, lHand, rElbow, rHand, lKnee, lFoot, rKnee, rFoot, head };
};
````

### FILE: src/ink.tsx
````tsx
// Comic-ink primitives for the animated survival serial: one palette, a hand-drawn "boil" (the outline wobbles a
// little every few frames, like redrawn animation), soft painted shading and paper grain. Everything is vector.
import React from "react";
import { loadFont as fBangers } from "@remotion/google-fonts/Bangers";
import { loadFont as fHand } from "@remotion/google-fonts/PermanentMarker";
export const BANG = fBangers("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;
export const HAND = fHand("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;

export const INK = "#26201d";
export const C = {
  ink: INK, skin: "#fbf6ec", skinShade: "#e6dccb", hair: "#2b2422", beanie: "#e3a22c", beanieShade: "#b97c17", jacket: "#5f6e3a", jacketShade: "#46522a",
  pants: "#3d4656", shoe: "#3a2d27", sweat: "#7cc8f2", alert: "#e5352b", glow: "#9fd6ff", paper: "#f3ead8",
};
export const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const ramp = (t: number, t0: number, d: number) => (d <= 0 ? (t >= t0 ? 1 : 0) : clamp((t - t0) / d));
export const ease = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
export const easeOut = (x: number) => 1 - Math.pow(1 - clamp(x), 3);
export const back = (x: number, s = 1.6) => { x = clamp(x); const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const rnd = (seed: number) => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };

/** filters every scene uses: `boil` wobbles outlines (seed steps every 3 frames), `soft` blurs shadows, `glowf` blooms lights */
export const Defs: React.FC<{ f: number }> = ({ f }) => (
  <defs>
    <filter id="boil" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves={2} seed={Math.floor(f / 3) % 7} result="n" />
      <feDisplacementMap in="SourceGraphic" in2="n" scale={3.2} xChannelSelector="R" yChannelSelector="G" />
    </filter>
    <filter id="soft"><feGaussianBlur stdDeviation="14" /></filter>
    <filter id="softS"><feGaussianBlur stdDeviation="5" /></filter>
    <filter id="glowf" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22" /></filter>
    <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={Math.floor(f / 2) % 50} /><feColorMatrix values="0 0 0 0 .3  0 0 0 0 .25  0 0 0 0 .2  0 0 0 .5 0" /></filter>
    <pattern id="tiles" width="64" height="34" patternUnits="userSpaceOnUse">
      <rect width="64" height="34" fill="#eef0ea" /><rect x="1.5" y="1.5" width="61" height="31" rx="3" fill="#f8f9f4" stroke="#c9cdc3" strokeWidth="2.5" />
      <rect x="6" y="5" width="30" height="6" rx="3" fill="#ffffff" opacity=".7" />
    </pattern>
  </defs>
);

/** paper grain over the whole frame + a painted vignette */
export const Finish: React.FC<{ v?: number }> = ({ v = 0.55 }) => (
  <>
    <rect width={1920} height={1080} filter="url(#grain)" opacity={0.16} style={{ mixBlendMode: "multiply" }} />
    <rect width={1920} height={1080} fill="url(#vig)" opacity={v} />
    <defs><radialGradient id="vig" cx="50%" cy="48%" r="75%"><stop offset="62%" stopColor="#000" stopOpacity="0" /><stop offset="100%" stopColor="#140d08" stopOpacity="0.85" /></radialGradient></defs>
  </>
);

/** a comic caption box (yellow card, ink border, slight tilt) that pops in */
export const Caption: React.FC<{ x: number; y: number; text: string; k: number; size?: number; rot?: number; fill?: string; color?: string }> = ({ x, y, text, k, size = 64, rot = -3, fill = "#ffd84a", color = INK }) => {
  if (k <= 0) return null;
  const w = text.length * size * 0.6 + size * 0.9, h = size * 1.45, sc = back(k, 2.2);
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${sc})`}>
      <rect x={-w / 2 + 8} y={-h / 2 + 10} width={w} height={h} rx={10} fill={INK} opacity={0.35} />
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={10} fill={fill} stroke={INK} strokeWidth={6} />
      <text x={0} y={size * 0.36} textAnchor="middle" fontFamily={BANG} fontSize={size} letterSpacing={2} fill={color}>{text}</text>
    </g>
  );
};

/** a lettered sound word (comic onomatopoeia) */
export const Sfx: React.FC<{ x: number; y: number; text: string; k: number; size?: number; rot?: number; fill?: string }> = ({ x, y, text, k, size = 90, rot = -8, fill = "#ffd84a" }) => {
  if (k <= 0) return null;
  return (
    <text x={x} y={y} transform={`rotate(${rot} ${x} ${y}) `} textAnchor="middle" fontFamily={BANG} fontSize={size * back(k, 2.5)} fill={fill} stroke={INK} strokeWidth={size * 0.09} paintOrder="stroke" opacity={Math.min(1, k * 3)} letterSpacing={3}>{text}</text>
  );
};
````

### FILE: src/Hero.tsx
````tsx
// The serial's rigged character, drawn in the comic-ink style: round head, mustard beanie (his symbol), olive jacket,
// stick limbs with mitten hands and shoes. Pose angles come from the engine's FK rig (engine/Figure: degrees from
// straight down, positive toward +x, absolute per segment). The face is fully animatable: eyes, brows, mouth, look,
// blink, sweat. Extras (`passenger`) reuse the rig with other colours and no beanie.
import React from "react";
import { joints, type Pose } from "./rig";
import { C, INK } from "./ink";

export type Face = { eyes?: "dot" | "wide" | "closed" | "squint" | "shut"; brow?: number; mouth?: "flat" | "smile" | "o" | "grit" | "frown" | "open" | "wobble"; look?: [number, number]; sweat?: number; blink?: boolean };
type P = { x: number; y: number };

export const Hero: React.FC<{
  x: number; y: number; s?: number; pose: Pose; face?: Face; f: number; facing?: 1 | -1; head?: number; hold?: "phone" | null; glow?: number; armsOver?: boolean;
  look?: { hair?: string; beanie?: string | null; jacket?: string; jacketShade?: string; pants?: string; skin?: string };
}> = ({ x, y, s = 1, pose, face = {}, f, facing = 1, head = 0, hold = null, glow = 0, look = {}, armsOver = false }) => {
  const j = joints(pose), drop = pose.drop ?? 0;
  const O: P = { x: 0, y: drop };
  const at = (p: P) => ({ x: O.x + p.x, y: O.y + p.y });
  const line = (...pts: P[]) => "M" + pts.map((p) => { const q = at(p); return `${q.x.toFixed(1)} ${q.y.toFixed(1)}`; }).join(" L");
  const skin = look.skin ?? C.skin, jacket = look.jacket ?? C.jacket, jShade = look.jacketShade ?? C.jacketShade, pants = look.pants ?? C.pants;
  const R = 62, sh = at(j.sh), hip = at(j.hip);
  const hc = at({ x: j.sh.x + Math.sin((pose.torso * Math.PI) / 180) * (R + 10), y: j.sh.y - Math.cos((pose.torso * Math.PI) / 180) * (R + 10) });
  const shoe = (k: P, ft: P, back: boolean) => { const a = at(ft), b = at(k), ang = Math.atan2(a.y - b.y, a.x - b.x) * 180 / Math.PI - 90;
    return <g transform={`translate(${a.x} ${a.y}) rotate(${ang})`}><path d="M-10 -6 Q -12 10 4 10 L 26 10 Q 32 2 22 -4 Z" fill={back ? "#2a201c" : C.shoe} stroke={INK} strokeWidth={4} strokeLinejoin="round" /></g>; };
  const hand = (p: P, back: boolean) => { const a = at(p); return <circle cx={a.x} cy={a.y} r={10} fill={back ? C.skinShade : skin} stroke={INK} strokeWidth={4.5} />; };
  const limb = (pts: P[], back: boolean, w = 13, colr?: string) => (<>
    <path d={line(...pts)} stroke={INK} strokeWidth={w + 6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    <path d={line(...pts)} stroke={colr ?? (back ? "#3d342f" : INK)} strokeWidth={w - 2} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={colr ? 1 : 0} />
  </>);
  // face
  const blinkNow = face.blink !== false && (f % 104 > 99);
  const eyes = blinkNow && face.eyes !== "wide" ? "closed" : face.eyes ?? "dot";
  const [lx, ly] = face.look ?? [0, 0], brow = face.brow ?? 0;
  const ex = [-15, 15], ey = -4;
  const eye = (cx: number, i: number) => {
    if (eyes === "closed") return <path key={i} d={`M${cx - 9} ${ey + 2} q 9 7 18 0`} stroke={INK} strokeWidth={4.5} fill="none" strokeLinecap="round" />;
    if (eyes === "shut") return <path key={i} d={`M${cx - 10} ${ey - 3} l 10 5 l 10 -5`} stroke={INK} strokeWidth={4.5} fill="none" strokeLinecap="round" strokeLinejoin="round" transform={i ? `scale(-1 1) translate(${-2 * cx} 0)` : undefined} />;
    if (eyes === "squint") return <path key={i} d={`M${cx - 9} ${ey} l 18 0`} stroke={INK} strokeWidth={5} strokeLinecap="round" />;
    if (eyes === "wide") return <g key={i}><ellipse cx={cx} cy={ey} rx={11} ry={13} fill="#fff" stroke={INK} strokeWidth={4} /><circle cx={cx + lx * 4} cy={ey + ly * 4} r={4.2} fill={INK} /></g>;
    return <ellipse key={i} cx={cx + lx * 3} cy={ey + ly * 3} rx={4.6} ry={6} fill={INK} />;
  };
  const mouths: Record<string, string> = {
    flat: "M-10 22 L 10 22", smile: "M-12 18 Q 0 30 12 18", frown: "M-11 27 Q 0 17 11 27", o: "M0 16 a 6 8 0 1 0 0.1 0 z",
    grit: "M-14 18 L 14 18 L 14 28 L -14 28 Z", open: "M-12 17 Q 0 40 12 17 Z", wobble: `M-13 24 q 4.5 -${4 + (f % 4)} 9 0 q 4.5 ${4 + (f % 4)} 9 0 q 4 -4 8 0`,
  };
  const m = face.mouth ?? "flat";
  const beanie = look.beanie === undefined ? C.beanie : look.beanie;
  return (
    <g transform={`translate(${x} ${y}) scale(${facing * s} ${s})`}>
      <ellipse cx={0} cy={O.y + 160 - drop} rx={70} ry={13} fill="#000" opacity={0.22} filter="url(#softS)" />
      {/* back limbs */}
      {limb([j.hip, j.lKnee, j.lFoot], true, 15)}{shoe(j.lKnee, j.lFoot, true)}
      {limb([j.sh, j.lElbow, j.lHand], true, 13)}{hand(j.lHand, true)}
      {/* torso: jacket with a zip line and a shaded side */}
      <path d={`M${hip.x} ${hip.y} L${sh.x} ${sh.y}`} stroke={INK} strokeWidth={50} strokeLinecap="round" />
      <path d={`M${hip.x} ${hip.y} L${sh.x} ${sh.y}`} stroke={jacket} strokeWidth={39} strokeLinecap="round" />
      <path d={`M${hip.x + 8} ${hip.y} L${sh.x + 8} ${sh.y + 4}`} stroke={jShade} strokeWidth={14} strokeLinecap="round" opacity={0.9} />
      <path d={`M${(hip.x + sh.x) / 2 - 2} ${hip.y - 4} L${sh.x - 2} ${sh.y + 14}`} stroke={INK} strokeWidth={2.5} opacity={0.55} />
      <path d={`M${hip.x - 22} ${hip.y + 6} L${hip.x + 22} ${hip.y + 6}`} stroke={pants} strokeWidth={14} strokeLinecap="round" />
      {/* front limbs */}
      {limb([j.hip, j.rKnee, j.rFoot], false, 15)}{shoe(j.rKnee, j.rFoot, false)}
      {hold === "phone" && (() => { const a = at(j.rHand); return (
        <g transform={`translate(${a.x} ${a.y}) rotate(-12)`}>
          {glow > 0 && <ellipse cx={0} cy={-30} rx={90} ry={110} fill={C.glow} opacity={0.35 * glow} filter="url(#glowf)" />}
          <rect x={-17} y={-62} width={34} height={60} rx={6} fill="#1a1a1e" stroke={INK} strokeWidth={4} />
          <rect x={-13} y={-57} width={26} height={48} rx={3} fill={glow > 0 ? (glow > 1 ? C.alert : C.glow) : "#2c3440"} />
        </g>); })()}
      {!armsOver && <>{limb([j.sh, j.rElbow, j.rHand], false, 13)}{hand(j.rHand, false)}</>}
      {/* head */}
      <g transform={`rotate(${head} ${hc.x} ${hc.y + R})`}>
        <circle cx={hc.x} cy={hc.y} r={R} fill={skin} stroke={INK} strokeWidth={6} />
        <path d={`M${hc.x + R * 0.2} ${hc.y + R * 0.95} A ${R} ${R} 0 0 0 ${hc.x + R * 0.95} ${hc.y + R * 0.25} Q ${hc.x + R * 0.55} ${hc.y + R * 0.75} ${hc.x + R * 0.2} ${hc.y + R * 0.95} Z`} fill={C.skinShade} />
        {glow > 0 && <circle cx={hc.x} cy={hc.y} r={R - 3} fill={glow > 1 ? C.alert : C.glow} opacity={0.22 * Math.min(1, glow)} />}
        {/* hair tufts under the beanie (or a full mop for passengers) */}
        {beanie ? <path d={`M${hc.x - R * 0.98} ${hc.y - R * 0.3} q 6 -16 18 -14 q -2 12 8 14 q 4 -14 16 -16 q -2 12 10 12`} fill={look.hair ?? C.hair} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          : <path d={`M${hc.x - R * 0.98} ${hc.y - R * 0.05} Q ${hc.x - R} ${hc.y - R * 1.15} ${hc.x + R * 0.1} ${hc.y - R * 1.06} Q ${hc.x + R * 1.05} ${hc.y - R * 1.0} ${hc.x + R * 0.98} ${hc.y - R * 0.2} Q ${hc.x + R * 0.4} ${hc.y - R * 0.62} ${hc.x - R * 0.98} ${hc.y - R * 0.05} Z`} fill={look.hair ?? C.hair} stroke={INK} strokeWidth={5} strokeLinejoin="round" />}
        {beanie && <g>
          <path d={`M${hc.x - R * 1.02} ${hc.y - R * 0.5} Q ${hc.x - R * 0.98} ${hc.y - R * 1.5} ${hc.x + R * 0.05} ${hc.y - R * 1.44} Q ${hc.x + R * 1.04} ${hc.y - R * 1.38} ${hc.x + R * 1.02} ${hc.y - R * 0.5} Z`} fill={beanie} stroke={INK} strokeWidth={5.5} strokeLinejoin="round" />
          <path d={`M${hc.x + R * 0.3} ${hc.y - R * 1.28} Q ${hc.x + R * 0.95} ${hc.y - R * 1.1} ${hc.x + R * 0.96} ${hc.y - R * 0.62}`} stroke={C.beanieShade} strokeWidth={12} fill="none" strokeLinecap="round" opacity={0.8} />
          <rect x={hc.x - R * 1.12} y={hc.y - R * 0.8} width={R * 2.24} height={R * 0.38} rx={R * 0.18} fill={beanie} stroke={INK} strokeWidth={5.5} />
          {[-0.7, -0.35, 0, 0.35, 0.7].map((u) => <path key={u} d={`M${hc.x + u * R} ${hc.y - R * 0.76} l 0 ${R * 0.3}`} stroke={C.beanieShade} strokeWidth={3.5} />)}
          <circle cx={hc.x - R * 0.05} cy={hc.y - R * 1.5} r={R * 0.18} fill={beanie} stroke={INK} strokeWidth={5} />
        </g>}
        <g transform={`translate(${hc.x + 4} ${hc.y + 12}) scale(1.25)`}>
          {ex.map((cx, i) => eye(cx, i))}
          {(eyes !== "closed" || brow !== 0) && <path d={`M-26 ${-24 - brow * 2} L -6 ${-20 + brow * 5} M 26 ${-24 - brow * 2} L 6 ${-20 + brow * 5}`} stroke={INK} strokeWidth={5} strokeLinecap="round" />}
          <path d={mouths[m]} stroke={INK} strokeWidth={4.5} fill={m === "o" || m === "open" || m === "grit" ? "#4a2420" : "none"} strokeLinecap="round" strokeLinejoin="round" />
          {m === "grit" && <path d="M-14 23 L 14 23 M -5 18 L -5 28 M 5 18 L 5 28" stroke="#f4efe6" strokeWidth={2.5} />}
        </g>
        {(face.sweat ?? 0) > 0 && <path d={`M${hc.x + R * 0.95} ${hc.y - R * 0.55 + (face.sweat ?? 0) * 18} q 9 16 0 22 q -9 -6 0 -22 z`} fill={C.sweat} stroke={INK} strokeWidth={3.5} />}
      </g>
      {armsOver && <>{limb([j.sh, j.lElbow, j.lHand], false, 13)}{hand(j.lHand, false)}{limb([j.sh, j.rElbow, j.rHand], false, 13)}{hand(j.rHand, false)}</>}
    </g>
  );
};

/** extra poses this serial needs on top of the engine's set */
export const MORE: Record<string, Pose> = {
  seatDoze: { torso: -6, lArm: [30, 92], rArm: [36, 96], lLeg: [84, 6], rLeg: [88, 8] },
  seatUp: { torso: 4, lArm: [20, 60], rArm: [42, 130], lLeg: [84, 4], rLeg: [88, 6] },
  seatPhone: { torso: 10, lArm: [24, 100], rArm: [34, 150], lLeg: [84, 4], rLeg: [88, 6] },
  standPhone: { torso: 4, lArm: [-12, -6], rArm: [30, 150], lLeg: [-7, -3], rLeg: [7, 3] },
  brace: { torso: 26, lArm: [-30, 40], rArm: [40, 110], lLeg: [-20, -10], rLeg: [30, 14] },
  cover: { torso: 50, lArm: [118, 178], rArm: [130, 194], lLeg: [82, 2], rLeg: [4, -88], drop: 76 },
  rise: { torso: 14, lArm: [-6, 10], rArm: [10, 26], lLeg: [-8, -4], rLeg: [8, 4] },
};
````

### FILE: src/Sets.tsx
````tsx
// Painted-comic sets drawn in code, all 1920x1080 and all animatable: night train carriage, metro station, a
// ground cross-section, the phone close-up and the blast-wave diagram. Thick ink outlines, flat colour with painted
// shading (gradients), soft light blooms. Every light, door, crack and particle is a parameter.
import React from "react";
import { BANG, C, HAND, INK, clamp, ease, lerp, ramp, rnd } from "./ink";

const OL = { stroke: INK, strokeWidth: 6, strokeLinejoin: "round" as const };

// ------------------------------------------------------------------ night train carriage
export const TrainCar: React.FC<{ t: number; door?: number; light?: number; clock?: string }> = ({ t, door = 0, light = 1, clock = "23:52" }) => {
  const r = rnd(7);
  const streaks = Array.from({ length: 26 }, (_, i) => ({ y: 160 + r() * 330, w: 60 + r() * 260, c: ["#ffcf6b", "#ff9b54", "#9fd6ff", "#ffe9a8", "#f76b6b"][i % 5], sp: 900 + r() * 900, o: r() * 2400 }));
  const win = (x: number, w: number, id: string) => (
    <g key={id}>
      <clipPath id={`w${id}`}><rect x={x} y={150} width={w} height={360} rx={34} /></clipPath>
      <g clipPath={`url(#w${id})`}>
        <rect x={x} y={150} width={w} height={360} fill="url(#night)" />
        {/* far city: dark blocks with windows, slow parallax */}
        {Array.from({ length: 9 }, (_, k) => { const bx = ((k * 230 - t * 160) % 2070 + 2070) % 2070 - 150, bh = 120 + ((k * 73) % 140);
          return <g key={k}><rect x={bx} y={510 - bh} width={150} height={bh} fill="#1a2234" />{Array.from({ length: 6 }, (_, q) => <rect key={q} x={bx + 18 + (q % 3) * 42} y={510 - bh + 20 + Math.floor(q / 3) * 38} width={18} height={14} fill="#ffd27a" opacity={(k + q) % 3 ? 0.75 : 0.15} />)}</g>; })}
        {/* near lights: fast blurred streaks */}
        {streaks.map((s, k) => { const sx = (((s.o - t * s.sp) % 2400) + 2400) % 2400 - 300; return <rect key={k} x={sx} y={s.y} width={s.w} height={5} rx={3} fill={s.c} opacity={0.85} filter="url(#softS)" />; })}
        <rect x={x} y={150} width={w} height={360} fill="url(#glass)" />
      </g>
      <rect x={x} y={150} width={w} height={360} rx={34} fill="none" stroke="#c9ccc8" strokeWidth={18} />
      <rect x={x - 9} y={141} width={w + 18} height={378} rx={42} fill="none" {...OL} />
      <rect x={x + 9} y={159} width={w - 18} height={342} rx={26} fill="none" stroke={INK} strokeWidth={3} />
    </g>
  );
  const dx = door * 190;
  return (
    <g>
      <defs>
        <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#0d1424" /><stop offset="1" stopColor="#24324f" /></linearGradient>
        <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".10" /><stop offset=".4" stopColor="#fff" stopOpacity="0" /><stop offset=".55" stopColor="#fff" stopOpacity=".07" /><stop offset=".6" stopColor="#fff" stopOpacity="0" /></linearGradient>
        <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#efe8d6" /><stop offset="1" stopColor="#d7cdb6" /></linearGradient>
        <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#5d5650" /><stop offset="1" stopColor="#3b3632" /></linearGradient>
        <linearGradient id="seat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a8288" /><stop offset="1" stopColor="#245a5e" /></linearGradient>
        <linearGradient id="chrome" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#8d9395" /><stop offset=".4" stopColor="#f2f4f4" /><stop offset="1" stopColor="#7c8284" /></linearGradient>
        <pattern id="stripe" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="url(#seat)" /><path d="M0 40 L40 0" stroke="#2c6b70" strokeWidth="6" /></pattern>
      </defs>
      <rect width={1920} height={1080} fill="url(#wall)" />
      {/* ceiling + light strips */}
      <path d="M0 0 H1920 V110 Q 960 140 0 110 Z" fill="#cfc6b1" {...OL} />
      {[260, 960, 1660].map((lx) => <g key={lx}><rect x={lx - 230} y={44} width={460} height={34} rx={17} fill="#fffdf2" {...OL} opacity={0.6 + 0.4 * light} /><ellipse cx={lx} cy={150} rx={420} ry={150} fill="#fff6d8" opacity={0.28 * light} filter="url(#glowf)" /></g>)}
      {/* ad cards above the windows (our own fictional ads) */}
      {[["SLEEP IS A SUPERPOWER", "#ffcf6b", 160], ["MERIDIAN LINE · NIGHT SERVICE", "#9fd6ff", 760]].map(([txt, col, ax]) => <g key={txt as string}><rect x={ax as number} y={84} width={420} height={44} rx={6} fill={col as string} {...OL} strokeWidth={4} /><text x={(ax as number) + 210} y={115} textAnchor="middle" fontFamily={BANG} fontSize={26} fill={INK} letterSpacing={1.5}>{txt}</text></g>)}
      {win(110, 520, "a")}{win(700, 520, "b")}
      {/* door with sliding panels; the platform shows behind */}
      <g>
        <rect x={1300} y={130} width={420} height={780} fill="#2a2f35" {...OL} />
        <rect x={1306} y={136} width={408} height={768} fill="url(#tiles)" opacity={door > 0 ? 1 : 0} />
        {door > 0 && <rect x={1306} y={136} width={408} height={768} fill="#fff8e0" opacity={0.25} />}
        {[0, 1].map((k) => { const px = k ? 1510 + dx : 1300 - dx; return (
          <g key={k}><rect x={px} y={130} width={210} height={780} fill="#8a96a1" {...OL} /><rect x={px + 30} y={190} width={150} height={300} rx={20} fill="url(#night)" {...OL} strokeWidth={5} /><rect x={px + (k ? 8 : 182)} y={560} width={18} height={130} rx={9} fill="#5b6670" {...OL} strokeWidth={4} /></g>); })}
        <rect x={1380} y={20} width={260} height={64} rx={8} fill="#111" {...OL} />
        <text x={1510} y={66} textAnchor="middle" fontFamily="monospace" fontWeight={700} fontSize={36} fill="#ff4a3a" letterSpacing={3} style={{ filter: "drop-shadow(0 0 6px #ff3020)" }}>{clock}</text>
      </g>
      {/* bench: back cushion, seat, frame */}
      <rect x={60} y={560} width={1200} height={150} rx={30} fill="url(#stripe)" {...OL} />
      <rect x={40} y={700} width={1240} height={64} rx={24} fill="url(#seat)" {...OL} />
      <rect x={60} y={764} width={1200} height={40} fill="#3e3a36" {...OL} />
      {/* floor */}
      <rect x={0} y={804} width={1920} height={276} fill="url(#floor)" />
      <path d="M0 804 H1920" {...OL} />
      {[0, 1, 2, 3, 4, 5].map((k) => <path key={k} d={`M${-200 + k * 420} 1080 L ${200 + k * 300} 804`} stroke="#4a4440" strokeWidth={4} />)}
      {/* poles */}
      {[650, 1270].map((px) => <g key={px}><rect x={px - 11} y={110} width={22} height={694} fill="url(#chrome)" {...OL} strokeWidth={4} /></g>)}
      <rect x={0} y={130} width={1300} height={16} rx={8} fill="url(#chrome)" {...OL} strokeWidth={4} />
      {[200, 420, 860, 1080].map((hx) => <g key={hx}><path d={`M${hx} 146 L ${hx} 182`} stroke={INK} strokeWidth={4} /><circle cx={hx} cy={196} r={14} fill="none" stroke="#e8e3d8" strokeWidth={8} /><circle cx={hx} cy={196} r={14} fill="none" stroke={INK} strokeWidth={3} /></g>)}
      <rect width={1920} height={1080} fill="#0b1020" opacity={(1 - light) * 0.75} />
    </g>
  );
};

// ------------------------------------------------------------------ metro station (side view across the tracks)
export const Station: React.FC<{ t: number; flash?: number; dark?: number; red?: number; cracks?: number; tunnelGlow?: number; pan?: number }> = ({ t, flash = 0, dark = 0, red = 0, cracks = 0, tunnelGlow = 0, pan = 0 }) => {
  const lampOn = 1 - dark;
  const crackPaths = ["M720 96 l 40 60 l -18 40 l 52 66 l -10 54", "M1180 110 l -30 70 l 44 30 l -20 80", "M300 340 l 60 30 l -10 50 l 70 40", "M1500 300 l -50 40 l 20 60 l -60 50 l 30 60"];
  return (
    <g>
      <defs>
        <linearGradient id="stCeil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a3f45" /><stop offset="1" stopColor="#5a6068" /></linearGradient>
        <linearGradient id="pit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#1b1a19" /><stop offset="1" stopColor="#2d2b28" /></linearGradient>
        <linearGradient id="plat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#a39d93" /><stop offset="1" stopColor="#7c776f" /></linearGradient>
        <radialGradient id="tun" cx="50%" cy="55%" r="60%"><stop offset="0" stopColor="#050505" /><stop offset="1" stopColor="#1d1c1b" /></radialGradient>
        <radialGradient id="tunW" cx="50%" cy="55%" r="55%"><stop offset="0" stopColor="#ffffff" /><stop offset=".6" stopColor="#fff6d6" /><stop offset="1" stopColor="#ffe08a" stopOpacity="0" /></radialGradient>
      </defs>
      <g transform={`translate(${-pan} 0)`}>
        <rect x={-400} y={0} width={4200} height={760} fill="url(#tiles)" />
        <rect x={-400} y={0} width={4200} height={110} fill="url(#stCeil)" />
        <path d="M-400 110 H3800" {...OL} />
        {/* station name band with roundel (fictional station) */}
        <rect x={-400} y={250} width={4200} height={86} fill="#1f4e8c" {...OL} />
        {[520, 1620, 2720].map((nx) => <g key={nx}><circle cx={nx} cy={293} r={70} fill="#fff" {...OL} /><circle cx={nx} cy={293} r={70} fill="none" stroke="#d6362b" strokeWidth={22} /><rect x={nx - 170} y={268} width={340} height={50} rx={8} fill="#1f4e8c" {...OL} strokeWidth={5} /><text x={nx} y={306} textAnchor="middle" fontFamily={BANG} fontSize={42} fill="#fff" letterSpacing={4}>MERIDIAN</text></g>)}
        {/* posters */}
        {[[860, "#ffcf6b", "LATE NIGHT JAZZ"], [1200, "#f28b6b", "MIND THE GAP"], [2060, "#9fd6ff", "LAST TRAIN 00:10"], [2760, "#b7e08a", "NIGHT OWL CAFE"]].map(([px, col, txt]) => <g key={txt as string}><rect x={px as number} y={420} width={220} height={290} fill={col as string} {...OL} /><rect x={(px as number) + 20} y={444} width={180} height={150} fill="#fff" opacity={0.55} /><text x={(px as number) + 110} y={660} textAnchor="middle" fontFamily={BANG} fontSize={30} fill={INK}>{txt}</text></g>)}
        {/* tunnel mouth (left) */}
        <path d="M-400 760 V 330 Q -110 200 180 330 V 760 Z" fill="#6c6a66" {...OL} />
        <path d="M-360 760 V 360 Q -110 250 140 360 V 760 Z" fill="url(#tun)" {...OL} />
        {tunnelGlow > 0 && <path d="M-360 760 V 360 Q -110 250 140 360 V 760 Z" fill="url(#tunW)" opacity={tunnelGlow} />}
        {tunnelGlow > 0 && <ellipse cx={-110} cy={560} rx={520 * (0.6 + tunnelGlow)} ry={420 * (0.6 + tunnelGlow)} fill="#fff8de" opacity={0.7 * tunnelGlow} filter="url(#glowf)" />}
        {/* lamps */}
        {[300, 900, 1500, 2100, 2700, 3300].map((lx, k) => { const on = lampOn * (dark > 0 && dark < 1 ? (Math.sin(t * 40 + k) > 0 ? 1 : 0.2) : 1);
          return <g key={lx}><rect x={lx - 120} y={110} width={240} height={30} rx={8} fill={on > 0.5 ? "#fffbe8" : "#6c6a60"} {...OL} strokeWidth={5} /><ellipse cx={lx} cy={260} rx={360} ry={220} fill="#fff4cc" opacity={0.3 * on} filter="url(#glowf)" /></g>; })}
        {/* cracks */}
        {cracks > 0 && crackPaths.map((d, k) => <path key={k} d={d} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={`${clamp(cracks * 1.4 - k * 0.15)} 1`} />)}
        {/* track pit and platform */}
        <rect x={-400} y={760} width={4200} height={110} fill="url(#pit)" />
        <rect x={-400} y={800} width={4200} height={12} fill="#7d7a76" /><rect x={-400} y={840} width={4200} height={12} fill="#7d7a76" />
        <rect x={-400} y={870} width={4200} height={210} fill="url(#plat)" />
        <rect x={-400} y={870} width={4200} height={22} fill="#f2c230" {...OL} strokeWidth={5} />
        {Array.from({ length: 100 }, (_, k) => <circle key={k} cx={-380 + k * 42} cy={910} r={6} fill="#c8a42a" />)}
      </g>
      {/* global light states */}
      {flash > 0 && <rect width={1920} height={1080} fill="#fffaf0" opacity={flash} />}
      {red > 0 && <rect width={1920} height={1080} fill="#b0160e" opacity={0.55 * red} style={{ mixBlendMode: "multiply" }} />}
      {dark > 0 && <rect width={1920} height={1080} fill="#05070c" opacity={0.86 * dark} />}
      {red > 0 && <rect width={1920} height={1080} fill="#ff3a22" opacity={0.10 * red * (0.8 + 0.2 * Math.sin(t * 6))} />}
    </g>
  );
};

/** a foreground tiled pillar (in front of the actors) */
export const Pillar: React.FC<{ x: number; w?: number }> = ({ x, w = 150 }) => (
  <g>
    <rect x={x} y={-10} width={w} height={1100} fill="url(#tiles)" {...OL} />
    <rect x={x} y={-10} width={w * 0.32} height={1100} fill="#2a2f3a" opacity={0.22} />
    <rect x={x + w * 0.78} y={-10} width={w * 0.22} height={1100} fill="#fff" opacity={0.25} />
    <rect x={x - 10} y={250} width={w + 20} height={86} fill="#1f4e8c" {...OL} />
  </g>
);

// ------------------------------------------------------------------ ground cross-section with the station inside
export const Section: React.FC<{ t: number; label: number; rule: number }> = ({ t, label, rule }) => {
  const r = rnd(3);
  return (
    <g>
      <defs><linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#1b2340" /><stop offset="1" stopColor="#4a4a6a" /></linearGradient></defs>
      <rect width={1920} height={300} fill="url(#dusk)" />
      {Array.from({ length: 14 }, (_, k) => { const h = 70 + r() * 150; return <g key={k}><rect x={k * 140 - 10} y={300 - h} width={120} height={h} fill="#151a2a" {...OL} strokeWidth={4} />{Array.from({ length: 4 }, (_, q) => <rect key={q} x={k * 140 + 10 + (q % 2) * 50} y={300 - h + 16 + Math.floor(q / 2) * 34} width={20} height={14} fill="#ffd27a" opacity={0.7} />)}</g>; })}
      <rect y={300} width={1920} height={200} fill="#7a5537" {...OL} />
      {Array.from({ length: 60 }, (_, k) => <ellipse key={k} cx={r() * 1920} cy={320 + r() * 170} rx={6 + r() * 12} ry={4 + r() * 6} fill="#5e3f27" />)}
      <rect y={500} width={1920} height={180} fill="#6b6660" {...OL} />
      {Array.from({ length: 30 }, (_, k) => <path key={k} d={`M${r() * 1920} ${520 + r() * 140} l ${20 + r() * 40} ${-10 + r() * 20}`} stroke="#4f4b46" strokeWidth={4} />)}
      <rect x={260} y={680} width={1400} height={50} fill="#a9a59d" {...OL} />
      <rect x={260} y={730} width={1400} height={250} fill="url(#tiles)" {...OL} />
      <rect x={260} y={930} width={1400} height={50} fill="#8d8a84" {...OL} />
      <rect y={980} width={1920} height={100} fill="#6b6660" {...OL} />
      {/* stair shaft from the street to the platform */}
      <path d="M180 300 L 320 300 L 520 930 L 380 930 Z" fill="#c9c4b8" {...OL} />
      {Array.from({ length: 14 }, (_, k) => <path key={k} d={`M${200 + k * 22} ${330 + k * 45} h 120`} stroke={INK} strokeWidth={3.5} />)}
      <rect x={170} y={260} width={160} height={42} rx={6} fill="#1f4e8c" {...OL} strokeWidth={4} /><text x={250} y={290} textAnchor="middle" fontFamily={BANG} fontSize={26} fill="#fff">METRO</text>
      {/* labels */}
      {[[1500, 400, "EARTH", 0], [1500, 590, "ROCK", 0.15], [1180, 705, "CONCRETE", 0.3]].map(([lx, ly, txt, d]) => { const k = ramp(label, d as number, 0.25); return k > 0 &&
        <g key={txt as string} opacity={k} transform={`translate(${lx} ${ly}) scale(${0.8 + 0.2 * k})`}><rect x={-120} y={-34} width={240} height={60} rx={8} fill="#fff" {...OL} strokeWidth={4} /><text x={0} y={10} textAnchor="middle" fontFamily={BANG} fontSize={38} fill={INK} letterSpacing={2}>{txt}</text></g>; })}
      {rule > 0 && <g opacity={rule}>
        <path d={`M1760 ${lerp(300, 700, 0)} L 1760 ${lerp(300, 720, ease(rule))}`} stroke="#ffd84a" strokeWidth={22} strokeLinecap="round" />
        <path d={`M1720 ${lerp(300, 720, ease(rule)) - 30} l 40 50 l 40 -50`} fill="none" stroke="#ffd84a" strokeWidth={22} strokeLinecap="round" strokeLinejoin="round" />
        <path d={`M1760 300 L 1760 ${lerp(300, 720, ease(rule))}`} stroke={INK} strokeWidth={4} fill="none" opacity={0.6} />
      </g>}
    </g>
  );
};

// ------------------------------------------------------------------ the alert on the phone, close up
export const PhoneClose: React.FC<{ t: number; t0: number; words: number[]; f: number }> = ({ t, t0, words, f }) => {
  const shake = t - t0 < 3.6 ? Math.sin(f * 2.3) * 5 * (Math.floor(f / 6) % 3 ? 1 : 0) : 0, k = ramp(t, t0, 0.35);
  const lines: [string, number, number][] = [["EMERGENCY ALERT", words[0], 52], ["TAKE SHELTER NOW", words[2], 58], ["THIS IS NOT A DRILL", words[5], 44]];
  const pulse = 0.6 + 0.4 * Math.sin(t * 9);
  return (
    <g transform={`translate(${shake} ${lerp(140, 0, ease(k))})`}>
      <ellipse cx={1010} cy={540} rx={620} ry={560} fill="#ff2a1a" opacity={0.35 * pulse} filter="url(#glowf)" />
      {/* sleeve + mitten hand */}
      <path d="M1530 1240 L 1290 930 L 1450 860 L 1710 1180 Z" fill={C.jacket} {...OL} />
      <path d="M1320 960 L 1450 890" stroke={C.jacketShade} strokeWidth={30} strokeLinecap="round" />
      <g transform="rotate(-6 1000 560)">
        <rect x={720} y={120} width={560} height={960} rx={70} fill="#16161a" {...OL} strokeWidth={9} />
        <rect x={752} y={170} width={496} height={860} rx={40} fill="#c41e14" />
        <rect x={752} y={170} width={496} height={860} rx={40} fill="#ff4a2e" opacity={0.35 * pulse} />
        <rect x={930} y={140} width={140} height={22} rx={11} fill="#000" />
        <g transform="translate(1000 330)"><path d="M0 -80 L 78 60 L -78 60 Z" fill="#ffd84a" {...OL} /><rect x={-8} y={-30} width={16} height={56} rx={7} fill={INK} /><circle cx={0} cy={44} r={9} fill={INK} /></g>
        {lines.map(([txt, at, sz], i) => { const u = ramp(t, at - 0.05, 0.22); return u > 0 && <text key={i} x={1000} y={540 + i * 150} textAnchor="middle" fontFamily={BANG} fontSize={sz * (0.85 + 0.15 * u)} fill={i === 1 ? "#fff" : "#ffe9e0"} opacity={u} letterSpacing={2}>{txt}</text>; })}
      </g>
      <circle cx={1300} cy={930} r={120} fill={C.skin} {...OL} strokeWidth={8} />
      <path d="M1230 870 q 30 -40 70 -10" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
    </g>
  );
};

// ------------------------------------------------------------------ light first, then the wave (diagram panel)
export const WavePanel: React.FC<{ t: number; tLight: number; tWave: number; tRule: number }> = ({ t, tLight, tWave, tRule }) => {
  const lk = ramp(t, tLight, 0.25), wk = clamp((t - tWave) / 5.2), X0 = 240, X1 = 1680, km = (X1 - X0) / 3;
  const front = X0 + (X1 - X0) * wk, secs = Math.min(9, wk * 9);
  return (
    <g>
      <rect width={1920} height={1080} fill={C.paper} />
      <rect x={70} y={70} width={1780} height={940} rx={18} fill="none" {...OL} strokeWidth={8} />
      <path d="M120 760 H1800" {...OL} strokeWidth={7} />
      {/* blast */}
      <g transform={`translate(${X0} 640)`}>
        {Array.from({ length: 14 }, (_, k) => <path key={k} d={`M0 0 L ${Math.cos(k * 0.449) * 150} ${Math.sin(k * 0.449) * 150}`} stroke="#ffcf3a" strokeWidth={14} strokeLinecap="round" opacity={0.9} />)}
        <circle r={86} fill="#fff6c8" {...OL} /><circle r={52} fill="#fffef6" />
      </g>
      {/* the light: arrives at once */}
      {lk > 0 && <g opacity={lk}><path d={`M${X0 + 110} 600 L ${lerp(X0 + 110, X1 - 70, ease(lk))} 600`} stroke="#ffcf3a" strokeWidth={16} strokeLinecap="round" /><text x={(X0 + X1) / 2} y={570} textAnchor="middle" fontFamily={BANG} fontSize={52} fill={INK}>LIGHT: INSTANT</text></g>}
      {/* the wave: travels */}
      {wk > 0 && [0, 1, 2].map((k) => <path key={k} d={`M${front - k * 34} 470 Q ${front + 60 - k * 34} 615 ${front - k * 34} 760`} fill="none" stroke="#d6362b" strokeWidth={14 - k * 4} strokeLinecap="round" opacity={1 - k * 0.3} />)}
      {/* km ticks with seconds */}
      {[1, 2, 3].map((n) => { const x = X0 + km * n, on = front >= x - 2; return <g key={n}><path d={`M${x} 745 v 32`} {...OL} strokeWidth={6} /><text x={x} y={830} textAnchor="middle" fontFamily={BANG} fontSize={44} fill={INK}>{n} KM</text>{on && <text x={x} y={890} textAnchor="middle" fontFamily={BANG} fontSize={50} fill="#d6362b">{n * 3} S</text>}</g>; })}
      {/* stopwatch */}
      <g transform="translate(1640 220)"><circle r={92} fill="#fff" {...OL} strokeWidth={8} /><rect x={-16} y={-122} width={32} height={30} rx={6} fill={INK} /><path d={`M0 0 L ${Math.sin(secs / 9 * 2 * Math.PI) * 70} ${-Math.cos(secs / 9 * 2 * Math.PI) * 70}`} stroke="#d6362b" strokeWidth={8} strokeLinecap="round" /><text y={40} textAnchor="middle" fontFamily={BANG} fontSize={44} fill={INK}>{secs.toFixed(1)}s</text></g>
      {tRule > 0 && ramp(t, tRule, 0.3) > 0 && <g transform={`translate(960 230) rotate(-3) scale(${0.6 + 0.4 * Math.min(1, ramp(t, tRule, 0.3) * 1.3)})`}><rect x={-400} y={-70} width={800} height={130} rx={14} fill="#ffd84a" {...OL} strokeWidth={8} /><text y={30} textAnchor="middle" fontFamily={BANG} fontSize={84} fill={INK} letterSpacing={3}>≈ 1 KM EVERY 3 S</text></g>}
      <text x={X1 - 20} y={720} textAnchor="middle" fontFamily={HAND} fontSize={40} fill={INK}>you</text>
    </g>
  );
};

/** falling dust: deterministic particles from the ceiling */
export const Dust: React.FC<{ t: number; t0: number; n?: number }> = ({ t, t0, n = 90 }) => {
  const r = rnd(11);
  return <g>{Array.from({ length: n }, (_, k) => { const x = r() * 1920, d = r() * 2.2, sp = 260 + r() * 420, sz = 2 + r() * 5, tt = t - t0 - d; if (tt < 0) return null; const y = 110 + tt * sp; if (y > 1100) return null;
    return <circle key={k} cx={x + Math.sin(tt * 3 + k) * 14} cy={y} r={sz} fill="#cbbfa8" opacity={0.85} />; })}
    {[600, 1150, 1500].map((x, k) => { const u = ramp(t, t0 + k * 0.3, 1.4); return u > 0 && u < 1 && <path key={k} d={`M${x} 110 Q ${x + 30} ${110 + u * 500} ${x - 20} ${110 + u * 900}`} stroke="#d9cfba" strokeWidth={22 * (1 - u) + 4} fill="none" opacity={0.6 * (1 - u)} />; })}</g>;
};
````

### FILE: src/BunkerDemo.tsx
````tsx
// 60-second animated demo of the second-person survival serial: the same painted-comic look and writing pattern as
// the studied channel, but everything MOVES: the character dozes, startles, runs, dives and rises; lights stream,
// doors slide, the tunnel flashes, the station shakes. Every event is pinned to a narrator word (timing.json).
import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { getPose, lerpPose, type Pose } from "./rig";
import timing from "../public/timing.json";
import { Hero, MORE, type Face } from "./Hero";
import { BANG, C, Caption, Defs, Finish, HAND, INK, Sfx, back, clamp, ease, easeOut, lerp, ramp } from "./ink";
import { Dust, PhoneClose, Pillar, Section, Station, TrainCar, WavePanel } from "./Sets";

type TL = { id: number; text: string; start: number; end: number; words: [string, number, number][] };
const LINES = (timing as unknown as { lines: TL[] }).lines;
const L = (id: number) => LINES[id - 1].start;
const W = (id: number, i: number) => LINES[id - 1].words[Math.min(i, LINES[id - 1].words.length - 1)][1];
export const BUNKER_DURATION = (timing as unknown as { duration: number }).duration;

const PASS = [
  { x: 1010, look: { beanie: null, hair: "#5a3a22", jacket: "#7a5b8c", jacketShade: "#5e4470", skin: "#f2d6b8" } },
  { x: 1190, look: { beanie: null, hair: "#1e1e1e", jacket: "#3f6f8f", jacketShade: "#2d5470", skin: "#8a5a3c" } },
];

/** camera: scale about a point, plus shake */
const Cam: React.FC<{ s: number; cx: number; cy: number; rot?: number; shake?: number; f: number; children: React.ReactNode }> = ({ s, cx, cy, rot = 0, shake = 0, f, children }) => {
  const sx = shake * (Math.sin(f * 1.9) * 0.7 + Math.sin(f * 3.7) * 0.3) * 22, sy = shake * (Math.cos(f * 2.3) * 0.7 + Math.sin(f * 4.1) * 0.3) * 16;
  return <g transform={`translate(${960 + sx} ${540 + sy}) rotate(${rot}) scale(${s}) translate(${-cx} ${-cy})`}>{children}</g>;
};

const Bubble: React.FC<{ x: number; y: number; k: number; pop: number; f: number }> = ({ x, y, k, pop, f }) => {
  if (k <= 0 || pop >= 1) return null;
  const sc = back(k, 1.8) * (1 + pop * 0.6), o = 1 - pop;
  return (
    <g transform={`translate(${x} ${y}) scale(${sc})`} opacity={o}>
      {[[-150, 190, 14], [-110, 150, 22]].map(([dx, dy, r], i) => <circle key={i} cx={dx} cy={dy} r={r} fill="#fff" stroke={INK} strokeWidth={5} />)}
      <path d="M-170 0 Q -190 -110 -60 -120 Q 0 -190 90 -120 Q 210 -120 190 0 Q 210 110 80 110 Q 0 160 -80 110 Q -200 110 -170 0 Z" fill="#fff" stroke={INK} strokeWidth={6} />
      <g transform={`translate(-95 -8) scale(0.8) rotate(${Math.sin(f * 0.2) * 4})`}><path d="M-50 0 Q -60 -60 0 -62 Q 60 -64 58 -6 Q 64 44 4 46 Q -58 50 -50 0 Z" fill="#f4a7b4" stroke={INK} strokeWidth={5} /><path d="M-30 -30 q 20 10 4 30 M 10 -44 q -6 30 20 40 M 30 10 q -24 4 -30 28" stroke="#c9667a" strokeWidth={5} fill="none" strokeLinecap="round" /></g>
      <text x={88} y={18} textAnchor="middle" fontFamily={HAND} fontSize={40} fill={INK}>it's fine</text>
    </g>
  );
};

const zzz = (t: number, x: number, y: number) => [0, 1, 2].map((k) => { const u = ((t * 0.55 + k / 3) % 1); return <text key={k} x={x + u * 60} y={y - u * 130} fontFamily={BANG} fontSize={38 + u * 30} fill={INK} opacity={Math.sin(u * Math.PI)}>Z</text>; });

export const BunkerDemo: React.FC = () => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), t = f / fps;
  let scene: React.ReactNode = null;

  // ---- 1 + 2 + 4 + 5: the carriage ------------------------------------------------------------------------
  if (t < L(3) - 0.15 || (t >= L(4) - 0.1 && t < L(6) - 0.15)) {
    const s2 = L(2), startle = W(2, 6) + 0.1, inS4 = t >= L(4) - 0.1, inS5 = t >= L(5) - 0.1;
    const phoneOn = (k: number) => ramp(t, W(2, 2) + k * 0.28, 0.08);
    const jolt = t >= startle && !inS4 ? Math.max(0, Math.sin(clamp((t - startle) / 0.35) * Math.PI)) * 34 : 0;
    // hero: seated doze -> startle -> standing with the phone -> shakes it off -> runs to the door
    let pose: Pose = MORE.seatDoze, face: Face = { eyes: "closed", mouth: "o", blink: false }, hx = 520, hy = 610, head = 0, hold: "phone" | null = null, glow = 0, facing: 1 | -1 = 1;
    if (!inS4) {
      head = t < startle ? 12 + Math.sin(t * 2.2) * 7 : 0;
      if (t >= startle) { pose = lerpPose(MORE.seatDoze, MORE.seatUp, easeOut(ramp(t, startle, 0.25))); face = { eyes: "wide", mouth: "o", brow: -1, sweat: ramp(t, startle + 0.4, 0.5) }; }
    } else {
      const standK = easeOut(ramp(t, L(4) - 0.1, 0.4));
      pose = lerpPose(MORE.seatPhone, MORE.standPhone, standK); hy = lerp(610, 640, standK); hx = lerp(520, 760, standK); hold = "phone"; glow = 1;
      face = { eyes: "wide", mouth: "flat", brow: -0.5, look: [0.3, 0.2] };
      if (t > W(4, 9)) face = { eyes: "dot", mouth: "smile", brow: 0.4, look: [0.4, 0.3] };    // "everything is fine"
      if (inS5) {
        const shakeHead = ramp(t, W(5, 1), 0.6);
        head = shakeHead > 0 && shakeHead < 1 ? Math.sin(shakeHead * Math.PI * 5) * 14 : 0;
        face = { eyes: shakeHead > 0 ? "squint" : "wide", mouth: "grit", brow: 1 };
        if (t > W(5, 4)) { hold = null; glow = 0; face = { eyes: "wide", mouth: "grit", brow: 1, sweat: 1 }; pose = lerpPose(MORE.standPhone, MORE.brace, easeOut(ramp(t, W(5, 4), 0.3))); }
        const runT0 = W(5, 10) - 0.15;
        if (t > runT0) { const rk = t - runT0; pose = getPose("run", f); hx = 760 + rk * 520; hy = 640; face = { eyes: "wide", mouth: "grit", brow: 1, sweat: 1 }; }
      }
    }
    const door = inS5 ? ease(ramp(t, W(5, 6), 0.7)) : 0;
    const camS = !inS4 ? lerp(1.12, 1.42, ease(clamp(t / 7))) * (1 + (t > startle ? 0.06 * easeOut(ramp(t, startle, 0.2)) : 0)) : inS5 ? lerp(1.3, 1.12, ease(ramp(t, L(5), 1.2))) : lerp(1.22, 1.34, ease(ramp(t, L(4), 7)));
    const camX = !inS4 ? lerp(860, 700, ease(clamp(t / 7))) : inS5 ? lerp(800, 1180, ease(ramp(t, W(5, 6), 2.2))) : lerp(900, 820, ease(ramp(t, L(4), 7)));
    const camY = !inS4 ? lerp(560, 540, ease(clamp(t / 7))) : 520;
    const sway = Math.sin(t * 1.3) * 0.35;
    scene = (
      <Cam s={camS} cx={camX} cy={camY} rot={sway} f={f}>
        <TrainCar t={t} door={door} clock={t < 3 ? "23:51" : "23:52"} light={1} />
        {PASS.map((p, k) => {
          const on = t >= s2 ? phoneOn(k) : 0, stand = inS4;
          const pp = stand ? MORE.seatPhone : on > 0 ? MORE.seatPhone : MORE.seatDoze;
          const fc: Face = on > 0 ? { eyes: "wide", mouth: k ? "o" : "flat", brow: -0.6, look: [0.3, 0.3] } : { eyes: "closed", mouth: "flat", blink: false };
          return <g key={k} filter="url(#boil)"><Hero x={p.x} y={610 - (stand ? 0 : 0)} s={0.92} pose={pp} face={fc} f={f + k * 37} head={on > 0 ? 6 : 10 + Math.sin(t * 1.7 + k) * 5} hold={on > 0 ? "phone" : null} glow={on} look={p.look} /></g>;
        })}
        {t >= s2 && !inS4 && PASS.map((p, k) => { const u = ramp(t, W(2, 2) + k * 0.28, 0.6); return u > 0 && u < 1 && [0, 1, 2].map((q) => <circle key={`${k}${q}`} cx={p.x + 40} cy={480} r={30 + q * 30 + u * 60} fill="none" stroke={C.glow} strokeWidth={6} opacity={(1 - u) * (1 - q * 0.25)} />); })}
        <g filter="url(#boil)"><Hero x={hx} y={hy - jolt} s={1} pose={pose} face={face} f={f} head={head} hold={hold} glow={glow} facing={facing} /></g>
        {t < startle && t > 0.6 && zzz(t, hx + 70, hy - 280)}
        {t >= startle && !inS4 && <g transform={`translate(${hx + 10} ${hy - 340}) scale(${back(ramp(t, startle, 0.3), 2.4)})`}><text x={-30} y={0} fontFamily={BANG} fontSize={120} fill="#d6362b" stroke={INK} strokeWidth={6} paintOrder="stroke">?!</text></g>}
        {inS4 && <Caption x={560} y={250} text="NORMALCY BIAS" k={ramp(t, W(4, 7) - 0.05, 0.3)} size={70} />}
        {inS4 && <Bubble x={1060} y={300} k={ramp(t, W(4, 10), 0.35)} pop={inS5 ? ramp(t, W(5, 3), 0.25) : 0} f={f} />}
        {inS5 && <Sfx x={1510} y={420} text="WHOOSH" k={ramp(t, W(5, 6), 0.3) * (1 - ramp(t, W(5, 8) + 0.3, 0.3))} size={80} rot={-6} />}
      </Cam>
    );
  }
  // ---- 3: the alert ----------------------------------------------------------------------------------------
  else if (t < L(4) - 0.1) {
    scene = (<>
      <g filter="url(#soft)" opacity={0.6}><TrainCar t={t} /></g>
      <rect width={1920} height={1080} fill="#120808" opacity={0.55} />
      <PhoneClose t={t} t0={L(3) - 0.15} words={[W(3, 0), W(3, 1), W(3, 2), W(3, 3), W(3, 4), W(3, 5)]} f={f} />
      <Sfx x={420} y={300} text="BZZZT" k={ramp(t, L(3) - 0.1, 0.3) * (1 - ramp(t, L(3) + 1.6, 0.4))} size={110} rot={-12} />
    </>);
  }
  // ---- 6: down is good (cross-section) ---------------------------------------------------------------------
  else if (t < L(7) - 0.1) {
    const t0 = L(6) - 0.15, u = clamp((t - t0) / 3.2), z = lerp(2.6, 1.0, ease(clamp((t - t0 - 0.4) / 2.4)));
    const pathK = clamp((t - t0) / 3.0), px = lerp(250, 470, pathK), py = lerp(300, 900, pathK);
    const runX = t - t0 > 3.0 ? 470 + (t - t0 - 3.0) * 160 : px, runY = t - t0 > 3.0 ? 900 : py;
    scene = (
      <Cam s={z} cx={lerp(runX, 960, ease(clamp((t - t0 - 0.4) / 2.4)))} cy={lerp(runY - 80, 540, ease(clamp((t - t0 - 0.4) / 2.4)))} f={f}>
        <Section t={t} label={ramp(t, W(6, 5) - 0.1, 1)} rule={ramp(t, W(6, 11) - 0.2, 0.6)} />
        <g filter="url(#boil)"><Hero x={runX} y={runY - 52} s={0.36} pose={getPose("run", f)} face={{ eyes: "wide", mouth: "grit", brow: 1 }} f={f} /></g>
        <Caption x={960} y={150} text="MORE ABOVE YOU = BETTER ODDS" k={ramp(t, W(6, 11) - 0.05, 0.3)} size={58} />
        {u < 0 ? null : null}
      </Cam>
    );
  }
  // ---- 7: the flash behind you ----------------------------------------------------------------------------
  else if (t < L(8) - 0.1) {
    const t0 = L(7) - 0.15, white = W(7, 6) - 0.3, glow = ease(ramp(t, white, 0.6)), wash = ramp(t, white + 0.2, 0.15) * (1 - ramp(t, white + 0.45, 0.7));
    const hx = 520 + (t - t0) * 230, shut = t > W(7, 7) - 0.1;
    const shadowLen = 520 * glow;
    scene = (
      <Cam s={1.2} cx={hx + 160} cy={560} f={f} shake={glow * 0.15}>
        <Station t={t} tunnelGlow={glow} pan={0} />
        {glow > 0 && <path d={`M${hx - 20} 868 L ${hx + 40} 868 L ${hx + 40 + shadowLen} 890 L ${hx - 20 + shadowLen} 900 Z`} fill="#1a120c" opacity={0.55 * glow} filter="url(#softS)" />}
        <g filter="url(#boil)"><Hero x={hx} y={700} s={1.05} pose={getPose("run", f)} face={shut ? { eyes: "shut", mouth: "grit", brow: 1, sweat: 1 } : { eyes: "wide", mouth: "grit", brow: 1 }} f={f} /></g>
        {[2100, 3000].map((px) => <Pillar key={px} x={px - (t - t0) * 60} />)}
        {wash > 0 && <rect x={-200} y={-200} width={2600} height={1500} fill="#fffaf0" opacity={0.9 * wash} />}
        <Caption x={hx + 120} y={260} text="DON'T LOOK BACK!" k={ramp(t, W(7, 7) - 0.05, 0.3)} size={80} rot={-4} fill="#ff6b4a" color="#fff" />
        {t > W(7, 14) - 0.1 && <g transform={`translate(${hx + 330} 470) scale(${back(ramp(t, W(7, 14) - 0.1, 0.3), 2)})`}><ellipse rx={90} ry={52} fill="#fff" stroke={INK} strokeWidth={7} /><circle r={30} fill="#3a6fb0" stroke={INK} strokeWidth={5} /><circle r={13} fill={INK} />{Array.from({ length: 8 }, (_, k) => <path key={k} d={`M${Math.cos(k * 0.785) * 110} ${Math.sin(k * 0.785) * 76} l ${Math.cos(k * 0.785) * 40} ${Math.sin(k * 0.785) * 28}`} stroke="#ffcf3a" strokeWidth={10} strokeLinecap="round" />)}</g>}
      </Cam>
    );
  }
  // ---- 8: light first, then the wave ----------------------------------------------------------------------
  else if (t < L(9) - 0.1) {
    const k = easeOut(ramp(t, L(8) - 0.15, 0.4));
    scene = <g transform={`translate(${(1 - k) * 1920} 0)`}><WavePanel t={t} tLight={W(8, 0) - 0.05} tWave={W(8, 4)} tRule={W(8, 13)} /></g>;
  }
  // ---- 9, 10, 11: count, dive, the shake, the red light ---------------------------------------------------
  else {
    const t9 = L(9) - 0.15, dive = W(9, 5) - 0.05, land = dive + 0.55, inS10 = t >= L(10) - 0.1, inS11 = t >= L(11) - 0.15;
    const pil = 1180;
    let hx = 300 + (t - t9) * 330, hy = 700, pose: Pose = getPose("run", f), face: Face = { eyes: "wide", mouth: "grit", brow: 1, sweat: 1 }, over = false;
    if (t >= dive) { const u = clamp((t - dive) / 0.55); hx = lerp(300 + (dive - t9) * 330, pil - 210, ease(u)); hy = 700 - Math.sin(u * Math.PI) * 120 + u * 0; pose = lerpPose(MORE.brace, MORE.cover, ease(u)); face = { eyes: "shut", mouth: "grit", brow: 1 }; over = u > 0.6; }
    if (t >= land) { hx = pil - 210; hy = 700; pose = MORE.cover; over = true; face = { eyes: "shut", mouth: "grit", brow: 1, sweat: 1 }; }
    const shakeK = inS10 ? Math.max(0, 1 - (t - W(10, 2)) / 3.2) * (t > W(10, 2) ? 1 : 0) : 0;
    const tremble = inS10 && !inS11 ? Math.sin(f * 2.1) * 3 : 0;
    const die = inS10 ? ramp(t, W(10, 11) - 0.05, 0.12) : 0, flick = W(10, 13), redK = ramp(t, W(10, 17) - 0.1, 0.5);
    let dark = die; if (t > flick && t < flick + 0.8) dark = Math.sin((t - flick) * 47) > 0.2 ? 0.2 : 1; if (t >= flick + 0.8) dark = 0.15;
    const red = t >= flick ? Math.max(redK, 0.6) : 0;
    if (inS11) { const rk = ease(ramp(t, L(11) + 0.1, 1.6)); pose = lerpPose(MORE.cover, MORE.rise, rk); over = rk < 0.4; face = rk < 0.5 ? { eyes: "shut", mouth: "grit", brow: 1 } : { eyes: "dot", mouth: "frown", brow: -0.8, look: [Math.sin((t - L(11)) * 1.6) * 0.8, 0], sweat: 1 }; if (t > W(11, 7)) face = { eyes: "dot", mouth: "flat", brow: 1.2, look: [0.6, 0.2], sweat: 1 }; }
    const camS = inS11 ? lerp(1.15, 1.75, ease(ramp(t, W(11, 5), 2.2))) : inS10 ? 1.12 : lerp(1.0, 1.12, ease(clamp((t - t9) / 4)));
    const camX = inS11 ? lerp(pil - 220, pil - 200, ease(ramp(t, W(11, 5), 2.2))) : inS10 ? pil - 160 : lerp(760, pil - 200, ease(clamp((t - t9) / 3.5)));
    const camY = inS11 ? lerp(600, 520, ease(ramp(t, W(11, 5), 2.2))) : 600;
    const flashAmb = !inS10 ? ramp(t, t9, 2) * 0.25 : 0;
    const nums = !inS10 ? [[W(9, 2), "9"], [W(9, 3), "8"]].map(([at, n], k) => { const u = ramp(t, (at as number) - 0.05, 0.25), out = 1 - ramp(t, (at as number) + 0.65, 0.2); return u > 0 && out > 0 ? <text key={k} x={960 + (k ? 170 : -170)} y={430} textAnchor="middle" fontFamily={BANG} fontSize={360 * back(u, 2.6)} fill="#d6362b" stroke={INK} strokeWidth={14} paintOrder="stroke" opacity={out}>{n}</text> : null; }) : null;
    scene = (<>
      <Cam s={camS} cx={camX} cy={camY} f={f} shake={shakeK * 1.3}>
        <Station t={t} dark={inS10 ? dark : 0} red={red} cracks={inS10 ? ramp(t, W(10, 3), 1.6) : 0} tunnelGlow={!inS10 ? 0.6 : 0} />
        <g filter="url(#boil)" transform={`translate(${tremble} 0)`}><Hero x={hx} y={hy} s={1.05} pose={pose} face={face} f={f} armsOver={over} /></g>
        <Pillar x={pil} w={170} />
        {inS10 && t > W(10, 4) - 0.1 && <Dust t={t} t0={W(10, 4) - 0.2} />}
      </Cam>
      {nums}
      {inS10 && !inS11 && <Sfx x={960} y={300} text="KRRRAKOOOM" k={ramp(t, W(10, 2) - 0.05, 0.3) * (1 - ramp(t, W(10, 2) + 1.6, 0.5))} size={150} rot={-5} fill="#ff8a3a" />}
    </>);
    if (flashAmb > 0) scene = <>{scene}<rect width={1920} height={1080} fill="#fff6e0" opacity={flashAmb} /></>;
  }

  // end card: the serial's mark
  const endK = ramp(t, BUNKER_DURATION - 1.6, 0.4);
  return (
    <AbsoluteFill style={{ background: "#120d0a" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <Defs f={f} />
        {scene}
        <Finish />
        {endK > 0 && <g opacity={endK}>
          <rect width={1920} height={1080} fill="#0c0806" opacity={0.55} />
          <text x={960} y={560} textAnchor="middle" fontFamily={BANG} fontSize={170} fill={C.beanie} stroke={INK} strokeWidth={10} paintOrder="stroke" letterSpacing={8}>LAST TRAIN</text>
          <text x={1710} y={140} textAnchor="end" fontFamily={HAND} fontSize={84} fill="#fff" transform="rotate(-4 1710 140)">Part 1</text>
        </g>}
      </svg>
    </AbsoluteFill>
  );
};
````

### FILE: tools/voice.py
````python
#!/usr/bin/env python3
"""Narration + timing. Kokoro (Apache-2.0) speaks script.txt one paragraph at a time with short gaps; faster-whisper
times the words inside each line's own clip (resampled to 16 kHz: Whisper reads raw arrays as 16 kHz).
Writes public/narration.wav (no lead) and public/timing.json (times on the video timeline = audio + LEAD).
  python tools/voice.py [voice]      default voice: am_michael"""
import json, pathlib, re, sys
import numpy as np, soundfile as sf
from kokoro import KPipeline
from faster_whisper import WhisperModel
ROOT = pathlib.Path(__file__).resolve().parents[1]
lines = [p.strip() for p in re.split(r"\n\s*\n", (ROOT / "script.txt").read_text()) if p.strip()]
pipe = KPipeline(lang_code="a"); sr = 24000; LEAD = 0.3; GAP = 0.32
wm = WhisperModel("small", device="cpu", compute_type="int8")
out, tl, pos = [], [], 0.0
for i, l in enumerate(lines):
    au = np.concatenate([np.asarray(a) for _, _, a in pipe(l, voice=sys.argv[1] if len(sys.argv) > 1 else "am_michael", speed=1.12)]).astype(np.float32)
    a16 = np.interp(np.arange(0, len(au), sr / 16000), np.arange(len(au)), au).astype(np.float32)
    segs, _ = wm.transcribe(a16, language="en", word_timestamps=True)
    words = [[w.word.strip(), round(LEAD + pos + w.start, 3), round(LEAD + pos + w.end, 3)] for s in segs for w in s.words]
    dur = len(au) / sr
    tl.append({"id": i + 1, "text": l, "start": round(LEAD + pos, 3), "end": round(LEAD + pos + dur, 3), "words": words})
    gap = GAP if i < len(lines) - 1 else 0
    out += [au, np.zeros(int(sr * gap), dtype=np.float32)]; pos += dur + gap
(ROOT / "public").mkdir(exist_ok=True)
sf.write(ROOT / "public/narration.wav", np.concatenate(out), sr)
json.dump({"duration": round(LEAD + pos + 1.0, 3), "lead": LEAD, "lang": "en", "lines": tl}, open(ROOT / "public/timing.json", "w"), indent=1)
print("seconds", round(pos, 1)); [print(x["id"], x["start"], x["end"], len(x["words"]), "words heard /", len(x["text"].split()), "written") for x in tl]
````

### FILE: tools/cues.py
````python
#!/usr/bin/env python3
"""Every sound effect pinned to the same narrator words the picture uses (reads public/timing.json, writes cues.json)."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
T = json.load(open(ROOT / "public/timing.json")); Ls = T["lines"]
L = lambda i: Ls[i - 1]["start"]
W = lambda i, k: Ls[i - 1]["words"][min(k, len(Ls[i - 1]["words"]) - 1)][1]
c = []
def add(kind, t, g=0.6, dur=None): c.append({"kind": kind, "t": round(t, 3), "gain": g, **({"dur": dur} if dur else {})})
def steps(a, b, step=0.24, g=0.32):
    x = a
    while x < b: add("tap", x, g); x += step
for k in range(3): add("glock", W(2, 2) + k * 0.28, 0.35)          # phones light up
add("impact", W(2, 6) + 0.1, 0.45)                                  # startle
for k in range(4): add("chime", L(3) - 0.1 + k * 0.42, 0.45)        # alert tone
add("snap", W(3, 2), 0.4); add("snap", W(3, 5), 0.4)
add("stamp", W(4, 7), 0.6); add("pop", W(4, 10), 0.5); add("snap", W(5, 3), 0.5)
add("whoosh", W(5, 6), 0.55, 0.9)                                   # doors
steps(W(5, 10) - 0.1, L(6) - 0.2)
for d in (0, 0.15, 0.3): add("pop", W(6, 5) - 0.1 + d, 0.4)         # layer labels
add("riser", W(6, 11) - 0.9, 0.35, 1.0); add("stamp", W(6, 11), 0.55)
steps(L(7) - 0.1, L(8) - 0.3, 0.22, 0.34)
white = W(7, 6) - 0.3; add("riser", white - 1.1, 0.5, 1.1); add("boom", white + 0.15, 0.55); add("stamp", W(7, 7), 0.55)
add("glock", W(8, 0) - 0.05, 0.4); add("whoosh", W(8, 4), 0.5, 5.0)
for n in range(1, 4): add("tick", W(8, 4) + 5.2 * n / 3, 0.5)
add("stamp", W(8, 13), 0.55)
steps(L(9) - 0.1, W(9, 5) - 0.05, 0.22, 0.34)
add("thunk", W(9, 2), 0.8); add("thunk", W(9, 3), 0.8)
add("whoosh", W(9, 5), 0.5, 0.6); add("impact", W(9, 5) + 0.55, 0.6)
add("boom", W(10, 2) - 0.1, 1.0); add("boom", W(10, 2) + 0.6, 0.6)
add("ticks", W(10, 4) - 0.1, 0.35, 2.0); add("click", W(10, 11) - 0.05, 0.6)
for k in range(5): add("click", W(10, 13) + k * 0.15, 0.35)
for k, g in enumerate((0.6, 0.5, 0.4)): add("heartbeat", L(11) + 0.2 + k, g)
add("impact", T["duration"] - 1.6, 0.7)
json.dump(c, open(ROOT / "cues.json", "w"), indent=0); print(len(c), "cues")
````

### FILE: tools/sfx_synth.py
````python
#!/usr/bin/env python
"""sfx_synth.py - every sound effect synthesised from a cue list (noise + partials; no samples, nothing to license).

  python tools/sfx_synth.py --cues videos/x/cues.json --duration 63.2 --out videos/x/sfx.wav

Kinds: pop (print/card lands) · slide (paper, string) · whoosh (camera move, route) · marker (highlighter) · pencil ·
tick · ticks (counter rolling) · snip · click · stamp · impact (title/number thump) · boom (big reveal) · heartbeat ·
riser · snap (a block landing on the beat) · thunk (numeral) · knife (cut) · glock (a rule note) · tap · paper · chime.
Writes 48 kHz stereo at full level; tools/mix_film.py sets the level under the voice."""
import argparse, json, math, pathlib
import numpy as np, soundfile as sf

SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument("--cues", required=True); ap.add_argument("--duration", type=float, required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
rng = np.random.default_rng(11)


def env(n, at=0.002, dec=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(at, 1e-4)) * np.exp(-t / dec)


def noise(d): return rng.standard_normal(int(d * SR))
def hp(x): return np.diff(np.concatenate([[0], x]))
def lp(x, k=8): return np.convolve(x, np.ones(k) / k, "same")
def sine(f, d, ph=0): t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t + ph)
def sweep(f0, f1, d): n = int(d * SR); f = np.linspace(f0, f1, n); return np.sin(2 * np.pi * np.cumsum(f) / SR)


def make(kind, dur=None):
    if kind == "pop": return 0.6 * lp(noise(0.12), 3) * env(int(.12 * SR), .001, .02) + 0.5 * sine(180, .12) * env(int(.12 * SR), .001, .03)
    if kind == "slide": d = dur or .45; n = int(d * SR); return lp(noise(d), 12) * np.hanning(n) * 0.8
    if kind == "whoosh": d = dur or .8; n = int(d * SR); x = lp(noise(d), 20); return x * np.hanning(n) ** 1.5 * 1.4
    if kind in ("marker", "pencil"):
        d = dur or .5; n = int(d * SR); x = hp(noise(d)) if kind == "pencil" else lp(noise(d), 4)
        return x * np.hanning(n) * (0.35 + 0.15 * np.sin(np.arange(n) / SR * 2 * np.pi * 9)) * (0.5 if kind == "pencil" else 0.6)
    if kind in ("tick", "click", "snip", "tap"): return hp(noise(.03)) * env(int(.03 * SR), .0005, .006) * (1.2 if kind == "snip" else 0.9)
    if kind == "ticks":
        d = dur or 1.0; out = np.zeros(int(d * SR) + SR // 10); k = 0
        for t in np.linspace(0, d, max(4, int(d * 14))): seg = make("tick"); i = int(t * SR); out[i:i + len(seg)] += seg * (0.6 + 0.4 * (k % 2)); k += 1
        return out
    if kind == "stamp": n = int(.35 * SR); return 0.9 * lp(noise(.35), 6) * env(n, .001, .05) + 0.9 * sine(70, .35) * env(n, .001, .09)
    if kind in ("impact", "thunk"):
        n = int(.6 * SR); t = np.arange(n) / SR; f = 45 + 80 * np.exp(-t / .05)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .16 if kind == "impact" else .1) * 1.1
    if kind == "boom": n = int(2.2 * SR); t = np.arange(n) / SR; f = 32 + 40 * np.exp(-t / .2); return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * lp(noise(2.2), 40)) * env(n, .005, .7)
    if kind == "heartbeat":
        out = np.zeros(int(.6 * SR))
        for off, g in ((0, 1), (.22, .7)): s = make("thunk") * g; i = int(off * SR); out[i:i + len(s)] += s[: len(out) - i]
        return out * 0.8
    if kind == "riser": d = dur or 1.2; n = int(d * SR); return (0.5 * sweep(200, 1400, d) * 0.15 + lp(noise(d), 6) * 0.5) * np.linspace(0, 1, n) ** 2
    if kind == "snap": n = int(.08 * SR); return hp(noise(.08)) * env(n, .0005, .008) + 0.4 * sine(1800, .08) * env(n, .0005, .01)
    if kind == "knife": d = .3; n = int(d * SR); return hp(noise(d)) * np.linspace(.2, 1, n) * env(n, .2, .05) * 0.6
    if kind == "glock": n = int(1.5 * SR); return (sine(1175, 1.5) + .3 * sine(1175 * 2.76, 1.5) + .1 * sine(1175 * 5.4, 1.5)) * env(n, .001, .6) * 0.5
    if kind == "paper": d = .3; return lp(noise(d), 5) * env(int(d * SR), .01, .08) * 0.6
    if kind == "key": n = int(.05 * SR); return (hp(noise(.05)) * 0.9 + 0.5 * sine(2400, .05)) * env(n, .0004, .007)                      # typewriter key
    if kind == "keys":
        d = dur or 1.0; out = np.zeros(int(d * SR) + SR // 10)
        for t in np.cumsum(0.06 + 0.07 * rng.random(int(d / 0.095))): 
            if t < d: seg = make("key"); i = int(t * SR); out[i:i + len(seg)] += seg * (0.6 + 0.4 * rng.random())
        return out
    if kind == "shutter": a = make("snap"); out = np.zeros(int(.16 * SR)); out[: len(a)] += a; i = int(.07 * SR); out[i:i + len(a)] += a[: len(out) - i] * 0.8; return out   # camera shutter
    if kind == "blip": n = int(.09 * SR); return sine(1320, .09) * env(n, .002, .02) * 0.5                                                 # interface blip
    if kind == "blipup": n = int(.16 * SR); return sweep(700, 1700, .16) * env(n, .002, .05) * 0.45
    if kind == "bell": n = int(2.0 * SR); return (sine(660, 2.0) + .6 * sine(660 * 2.4, 2.0) + .25 * sine(660 * 3.9, 2.0)) * env(n, .002, .8) * 0.35
    if kind == "projector": d = dur or .9; n = int(d * SR); t = np.arange(n) / SR; return (hp(noise(d)) * (0.5 + 0.5 * (np.sin(2 * np.pi * 18 * t) > 0.6))) * np.hanning(n) * 0.5   # film gate rattle
    if kind == "swell": d = dur or 1.4; n = int(d * SR); return (sine(110, d) + .5 * sine(165, d) + .3 * sine(220, d)) * np.hanning(n) * 0.5       # warm pad swell
    if kind == "thud": n = int(.25 * SR); return (sine(95, .25) + 0.5 * lp(noise(.25), 10)) * env(n, .001, .05)                              # object set down
    if kind == "zip": d = .22; return sweep(300, 2600, d) * 0.25 * np.hanning(int(d * SR)) + hp(noise(d)) * 0.2 * np.hanning(int(d * SR))     # fast pass
    if kind == "boing": n = int(.5 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / .2)) / SR) * env(n, .002, .15) * 0.6
    if kind == "chalk": d = dur or .5; n = int(d * SR); return hp(lp(noise(d), 2)) * np.hanning(n) * (0.5 + 0.5 * (rng.random(n) > 0.4)) * 0.7
    if kind == "chime": n = int(1.2 * SR); return (sine(880, 1.2) + .5 * sine(1320, 1.2)) * env(n, .002, .5) * 0.4
    return np.zeros(1)


cues = json.loads(pathlib.Path(a.cues).read_text())
buf = np.zeros((int((a.duration + 3) * SR), 2))
for c in cues:
    s = make(c["kind"], c.get("dur")); s = s / (np.abs(s).max() + 1e-9) * min(1.0, c.get("gain", 0.6))
    i = int(c["t"] * SR); pan = c.get("pan", rng.uniform(-0.25, 0.25))
    if i >= len(buf) or i < 0: continue
    s = s[: len(buf) - i]; buf[i:i + len(s), 0] += s * math.cos((pan + 1) * math.pi / 4) * 1.41; buf[i:i + len(s), 1] += s * math.sin((pan + 1) * math.pi / 4) * 1.41
buf = buf[: int(a.duration * SR)]
buf /= max(1.0, np.abs(buf).max() / 0.95)
sf.write(a.out, buf.astype(np.float32), SR)
print(f"sfx: {a.out} ({len(cues)} cues, {a.duration:.1f}s)")
````

### FILE: tools/make_pulse_track.py
````python
#!/usr/bin/env python
"""make_pulse_track.py - synthesise a royalty-free mood track at an exact BPM so cuts can sit on the beat grid.
  python tools/make_pulse_track.py --bpm 145.2 --dur 14 --mood dark --out public/<dir>/pulse.wav
moods: dark (sub drone + soft kick + off-beat tick), bright (pluck arp + kick + clap), calm (pad + sparse tick)
Beat 0 is at t=0, so with BPM = 60*n/T a moment T seconds in lands exactly on beat n. Own synthesis: no credit needed."""
import argparse, numpy as np, soundfile as sf
ap = argparse.ArgumentParser(); ap.add_argument("--bpm", type=float, required=True); ap.add_argument("--dur", type=float, default=14); ap.add_argument("--mood", default="dark"); ap.add_argument("--out", required=True)
a = ap.parse_args(); sr = 44100; n = int(a.dur * sr); t = np.arange(n) / sr; beat = 60 / a.bpm; rng = np.random.default_rng(3)
y = np.zeros(n)
def add(sig, at):
    i = int(at * sr); j = min(n, i + len(sig))
    if i < n: y[i:j] += sig[: j - i]
def kick(vol):
    k = np.arange(int(0.32 * sr)) / sr; f = 48 + 90 * np.exp(-k * 28); return vol * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-k * 9)
def tick(vol, hp=True):
    k = np.arange(int(0.05 * sr)) / sr; s = rng.standard_normal(len(k)) * np.exp(-k * 90); return vol * (np.diff(s, prepend=0) if hp else s)
def clap(vol):
    k = np.arange(int(0.18 * sr)) / sr; s = rng.standard_normal(len(k)); return vol * np.convolve(s, np.ones(6) / 6, "same") * np.exp(-k * 24)
if a.mood == "dark":
    drone = 0.20 * np.sin(2 * np.pi * 55 * t) + 0.09 * np.sin(2 * np.pi * 55.4 * t + 1) + 0.05 * np.sin(2 * np.pi * 82.4 * t)
    y += drone * (0.55 + 0.45 * np.sin(2 * np.pi * t / (beat * 16) - 1.2) ** 2)
    for b in np.arange(0, a.dur, beat): add(kick(0.55), b)
    for b in np.arange(beat / 2, a.dur, beat): add(tick(0.10), b)
elif a.mood == "bright":
    notes = [220, 277.2, 329.6, 440]
    for i, b in enumerate(np.arange(0, a.dur, beat / 2)):
        f = notes[i % 4]; k = np.arange(int(0.2 * sr)) / sr; add(0.16 * np.sin(2 * np.pi * f * k) * np.exp(-k * 14), b)
    for b in np.arange(0, a.dur, beat): add(kick(0.5), b)
    for b in np.arange(beat, a.dur, beat * 2): add(clap(0.25), b)
else:
    y += 0.10 * np.sin(2 * np.pi * 110 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 7)) + 0.06 * np.sin(2 * np.pi * 164.8 * t)
    for b in np.arange(0, a.dur, beat * 2): add(tick(0.08), b)
d = int(0.08 * sr * 10); echo = np.zeros(n); echo[int(0.23 * sr):] += 0.28 * y[: n - int(0.23 * sr)]; y = y + echo   # tiny room
y = np.tanh(y * 1.4); y /= max(1e-6, np.abs(y).max()); y *= 0.8
fade = int(0.4 * sr); y[:200] *= np.linspace(0, 1, 200); y[-fade:] *= np.linspace(1, 0, fade)
sf.write(a.out, y.astype(np.float32), sr); print("wrote", a.out, f"{a.bpm} BPM, beat {beat:.4f}s")
````

### FILE: tools/mix_film.py
````python
#!/usr/bin/env python
"""mix_film.py - voice + effects + optional music into one master: compressed voice, music ducked under it, two-pass loudnorm.

  python tools/mix_film.py --voice narration.wav --sfx sfx.wav [--music score.wav] --out mix.m4a [--lufs -16] [--lead 0.15]
                           [--sfx-db -4] [--music-db -6] [--duck 10]

Voice: high-pass 70 Hz, gentle compression, placed at --lead. Music: side-chain ducked by the voice (~--duck dB) so it
swells in the gaps. Effects ride on top. The whole mix is measured, then normalised to --lufs with a -1.5 dBTP ceiling
(ffmpeg loudnorm, two passes), so nothing pumps. --stems also writes the ducked music for checking its level."""
import argparse, json, re, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--voice", required=True); ap.add_argument("--sfx"); ap.add_argument("--music"); ap.add_argument("--out", required=True)
ap.add_argument("--lufs", type=float, default=-16); ap.add_argument("--lead", type=float, default=0.0)
ap.add_argument("--sfx-db", type=float, default=-4); ap.add_argument("--music-db", type=float, default=-6); ap.add_argument("--duck", type=float, default=10)
a = ap.parse_args()

ins = ["-i", a.voice] + (["-i", a.sfx] if a.sfx else []) + (["-i", a.music] if a.music else [])
ms = int(a.lead * 1000)
f = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,adelay={ms}|{ms}[v0]"]
mixin = ["[v]"]; k = 1
if a.sfx:
    f.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.sfx_db}dB[s]"); mixin.append("[s]"); k += 1
if a.music:
    f.append("[v0]asplit=2[v][vk]")
    f.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.music_db}dB[m0]")
    ratio = max(2, a.duck / 2)
    f.append(f"[m0][vk]sidechaincompress=threshold=0.03:ratio={ratio}:attack=40:release=400[m]"); mixin.append("[m]")
if not a.music: f.append("[v0]anull[v]")
f.append(f"{''.join(mixin)}amix=inputs={len(mixin)}:normalize=0:duration=longest[mx]")
graph = ";".join(f)


def run(extra_filter, out, pre=False):
    cmd = ["ffmpeg", "-v", "info" if pre else "error", "-y", *ins, "-filter_complex", graph + ";[mx]" + extra_filter + "[o]", "-map", "[o]"]
    cmd += ["-f", "null", "-"] if pre else ["-c:a", "aac", "-b:a", "256k", out]
    return subprocess.run(cmd, capture_output=True, text=True)


r = run(f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11:print_format=json", None, pre=True)
m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S).group(0))
second = (f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,alimiter=limit=0.84:level=false")
r2 = run(second, a.out)
if r2.returncode: raise SystemExit(r2.stderr[-800:])
print(f"mix: {a.out} (measured {float(m['input_i']):.2f} LUFS -> {a.lufs})")
````

### FILE: public/timing.json
````json
{
 "duration": 65.475,
 "lead": 0.3,
 "lang": "en",
 "lines": [
  {
   "id": 1,
   "text": "It's eleven fifty two on a Friday night. You're on the last train home, half asleep against the window.",
   "start": 0.3,
   "end": 7.125,
   "words": [
    [
     "It's",
     0.3,
     0.82
    ],
    [
     "11",
     0.82,
     1.0
    ],
    [
     ".52",
     1.0,
     1.44
    ],
    [
     "on",
     1.44,
     1.9
    ],
    [
     "a",
     1.9,
     2.04
    ],
    [
     "Friday",
     2.04,
     2.22
    ],
    [
     "night.",
     2.22,
     2.64
    ],
    [
     "You're",
     3.28,
     3.44
    ],
    [
     "on",
     3.44,
     3.52
    ],
    [
     "the",
     3.52,
     3.62
    ],
    [
     "last",
     3.62,
     3.92
    ],
    [
     "train",
     3.92,
     4.26
    ],
    [
     "home,",
     4.26,
     4.64
    ],
    [
     "half",
     5.06,
     5.26
    ],
    [
     "asleep",
     5.26,
     5.62
    ],
    [
     "against",
     5.62,
     5.98
    ],
    [
     "the",
     5.98,
     6.18
    ],
    [
     "window.",
     6.18,
     6.42
    ]
   ]
  },
  {
   "id": 2,
   "text": "Then every phone in the carriage lights up at once.",
   "start": 7.445,
   "end": 10.745,
   "words": [
    [
     "Then",
     7.445,
     7.945
    ],
    [
     "every",
     7.945,
     8.305
    ],
    [
     "phone",
     8.305,
     8.685
    ],
    [
     "in",
     8.685,
     8.805
    ],
    [
     "the",
     8.805,
     8.905
    ],
    [
     "carriage",
     8.905,
     9.165
    ],
    [
     "lights",
     9.165,
     9.505
    ],
    [
     "up",
     9.505,
     9.745
    ],
    [
     "at",
     9.745,
     9.845
    ],
    [
     "once.",
     9.845,
     10.045
    ]
   ]
  },
  {
   "id": 3,
   "text": "Emergency alert. Take shelter now. This is not a drill.",
   "start": 11.065,
   "end": 15.24,
   "words": [
    [
     "Emergency",
     11.065,
     11.785
    ],
    [
     "alert.",
     11.785,
     12.245
    ],
    [
     "Take",
     12.545,
     12.705
    ],
    [
     "shelter",
     12.705,
     13.085
    ],
    [
     "now.",
     13.085,
     13.425
    ],
    [
     "This",
     13.685,
     13.805
    ],
    [
     "is",
     13.805,
     13.945
    ],
    [
     "not",
     13.945,
     14.145
    ],
    [
     "a",
     14.145,
     14.285
    ],
    [
     "drill.",
     14.285,
     14.545
    ]
   ]
  },
  {
   "id": 4,
   "text": "Nobody moves. There's a name for that. Normalcy bias. Your brain keeps insisting everything is fine.",
   "start": 15.56,
   "end": 22.76,
   "words": [
    [
     "Nobody",
     15.56,
     16.2
    ],
    [
     "moves.",
     16.2,
     16.72
    ],
    [
     "There's",
     17.18,
     17.32
    ],
    [
     "a",
     17.32,
     17.38
    ],
    [
     "name",
     17.38,
     17.58
    ],
    [
     "for",
     17.58,
     17.76
    ],
    [
     "that.",
     17.76,
     17.98
    ],
    [
     "Normalcy",
     18.34,
     18.8
    ],
    [
     "bias.",
     18.8,
     19.18
    ],
    [
     "Your",
     19.68,
     19.76
    ],
    [
     "brain",
     19.76,
     20.06
    ],
    [
     "keeps",
     20.06,
     20.38
    ],
    [
     "insisting",
     20.38,
     21.1
    ],
    [
     "everything",
     21.1,
     21.42
    ],
    [
     "is",
     21.42,
     21.78
    ],
    [
     "fine.",
     21.78,
     22.1
    ]
   ]
  },
  {
   "id": 5,
   "text": "You break the spell first. The doors slide open, and you run.",
   "start": 23.08,
   "end": 27.23,
   "words": [
    [
     "You",
     23.08,
     23.52
    ],
    [
     "break",
     23.52,
     23.7
    ],
    [
     "the",
     23.7,
     23.9
    ],
    [
     "spell",
     23.9,
     24.1
    ],
    [
     "first.",
     24.1,
     24.4
    ],
    [
     "The",
     24.94,
     24.98
    ],
    [
     "doors",
     24.98,
     25.22
    ],
    [
     "slide",
     25.22,
     25.6
    ],
    [
     "open",
     25.6,
     25.94
    ],
    [
     "and",
     25.94,
     26.2
    ],
    [
     "you",
     26.2,
     26.32
    ],
    [
     "run.",
     26.32,
     26.58
    ]
   ]
  },
  {
   "id": 6,
   "text": "Down is good. The more concrete and earth above you, the better your odds.",
   "start": 27.55,
   "end": 32.375,
   "words": [
    [
     "Down",
     27.55,
     28.07
    ],
    [
     "is",
     28.07,
     28.27
    ],
    [
     "good",
     28.27,
     28.53
    ],
    [
     "the",
     28.53,
     29.13
    ],
    [
     "more",
     29.13,
     29.29
    ],
    [
     "concrete",
     29.29,
     29.81
    ],
    [
     "and",
     29.81,
     29.99
    ],
    [
     "earth",
     29.99,
     30.25
    ],
    [
     "above",
     30.25,
     30.51
    ],
    [
     "you",
     30.51,
     30.75
    ],
    [
     "the",
     30.75,
     30.89
    ],
    [
     "better",
     30.89,
     31.13
    ],
    [
     "your",
     31.13,
     31.37
    ],
    [
     "odds",
     31.37,
     31.71
    ]
   ]
  },
  {
   "id": 7,
   "text": "Then the tunnel behind you turns white. Don't look back. A flash like that can burn your eyes from miles away.",
   "start": 32.695,
   "end": 39.87,
   "words": [
    [
     "Then",
     32.695,
     33.155
    ],
    [
     "the",
     33.155,
     33.255
    ],
    [
     "tunnel",
     33.255,
     33.515
    ],
    [
     "behind",
     33.515,
     33.875
    ],
    [
     "you",
     33.875,
     34.115
    ],
    [
     "turns",
     34.115,
     34.375
    ],
    [
     "white,",
     34.375,
     34.695
    ],
    [
     "don't",
     35.215,
     35.435
    ],
    [
     "look",
     35.435,
     35.555
    ],
    [
     "back,",
     35.555,
     35.835
    ],
    [
     "a",
     36.275,
     36.455
    ],
    [
     "flashlight",
     36.455,
     36.895
    ],
    [
     "that",
     36.895,
     37.235
    ],
    [
     "can",
     37.235,
     37.415
    ],
    [
     "burn",
     37.415,
     37.695
    ],
    [
     "your",
     37.695,
     37.895
    ],
    [
     "eyes",
     37.895,
     38.255
    ],
    [
     "from",
     38.255,
     38.455
    ],
    [
     "miles",
     38.455,
     38.795
    ],
    [
     "away.",
     38.795,
     39.175
    ]
   ]
  },
  {
   "id": 8,
   "text": "Light arrives first. The blast wave follows at about the speed of sound. Roughly one kilometre every three seconds.",
   "start": 40.19,
   "end": 48.04,
   "words": [
    [
     "Light",
     40.19,
     40.75
    ],
    [
     "arrives",
     40.75,
     41.21
    ],
    [
     "first.",
     41.21,
     41.57
    ],
    [
     "The",
     42.11,
     42.19
    ],
    [
     "blast",
     42.19,
     42.47
    ],
    [
     "wave",
     42.47,
     42.81
    ],
    [
     "follows",
     42.81,
     43.29
    ],
    [
     "at",
     43.29,
     43.53
    ],
    [
     "about",
     43.53,
     43.69
    ],
    [
     "the",
     43.69,
     43.89
    ],
    [
     "speed",
     43.89,
     44.11
    ],
    [
     "of",
     44.11,
     44.25
    ],
    [
     "sound,",
     44.25,
     44.71
    ],
    [
     "roughly",
     45.09,
     45.45
    ],
    [
     "one",
     45.45,
     45.77
    ],
    [
     "kilometer",
     45.77,
     46.23
    ],
    [
     "every",
     46.23,
     46.67
    ],
    [
     "three",
     46.67,
     46.97
    ],
    [
     "seconds.",
     46.97,
     47.33
    ]
   ]
  },
  {
   "id": 9,
   "text": "You count. Nine. Eight. You dive behind a pillar and cover your head.",
   "start": 48.36,
   "end": 53.085,
   "words": [
    [
     "You",
     48.36,
     48.82
    ],
    [
     "count",
     48.82,
     49.08
    ],
    [
     "nine,",
     49.08,
     49.52
    ],
    [
     "eight.",
     49.86,
     50.06
    ],
    [
     "You",
     50.54,
     50.54
    ],
    [
     "dive",
     50.54,
     50.76
    ],
    [
     "behind",
     50.76,
     51.1
    ],
    [
     "a",
     51.1,
     51.3
    ],
    [
     "pillar",
     51.3,
     51.52
    ],
    [
     "and",
     51.52,
     51.72
    ],
    [
     "cover",
     51.72,
     51.98
    ],
    [
     "your",
     51.98,
     52.18
    ],
    [
     "head.",
     52.18,
     52.46
    ]
   ]
  },
  {
   "id": 10,
   "text": "The whole station shakes. Dust pours from the ceiling. The lights die, then flicker back in a dull red.",
   "start": 53.405,
   "end": 60.155,
   "words": [
    [
     "The",
     53.405,
     53.825
    ],
    [
     "whole",
     53.825,
     53.985
    ],
    [
     "station",
     53.985,
     54.345
    ],
    [
     "shakes.",
     54.345,
     54.745
    ],
    [
     "Dust",
     55.245,
     55.345
    ],
    [
     "pours",
     55.345,
     55.845
    ],
    [
     "from",
     55.845,
     55.965
    ],
    [
     "the",
     55.965,
     56.085
    ],
    [
     "ceiling.",
     56.085,
     56.405
    ],
    [
     "The",
     56.945,
     56.985
    ],
    [
     "lights",
     56.985,
     57.265
    ],
    [
     "die,",
     57.265,
     57.625
    ],
    [
     "then",
     57.865,
     57.985
    ],
    [
     "flicker",
     57.985,
     58.405
    ],
    [
     "back",
     58.405,
     58.625
    ],
    [
     "in",
     58.625,
     58.805
    ],
    [
     "a",
     58.805,
     58.905
    ],
    [
     "dull",
     58.905,
     59.145
    ],
    [
     "red.",
     59.145,
     59.465
    ]
   ]
  },
  {
   "id": 11,
   "text": "You're alive. And surviving the blast was the easy part.",
   "start": 60.475,
   "end": 64.475,
   "words": [
    [
     "You're",
     60.475,
     61.015
    ],
    [
     "alive,",
     61.015,
     61.335
    ],
    [
     "and",
     61.815,
     61.895
    ],
    [
     "surviving",
     61.895,
     62.235
    ],
    [
     "the",
     62.235,
     62.495
    ],
    [
     "blast",
     62.495,
     62.795
    ],
    [
     "was",
     62.795,
     63.075
    ],
    [
     "the",
     63.075,
     63.235
    ],
    [
     "easy",
     63.235,
     63.495
    ],
    [
     "part.",
     63.495,
     63.835
    ]
   ]
  }
 ]
}
````
