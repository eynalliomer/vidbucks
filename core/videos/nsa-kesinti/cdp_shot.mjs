// cdp_shot.mjs - a clean, cropped capture of a news article (headline, byline, date, first paragraphs) for on-screen
// citation. Drives the local Chrome over the DevTools protocol: loads the page, hides ads, overlays, consent banners and
// sticky bars, then clips the region around the <h1>.  View-only; nothing but the PNG is stored.
//   node videos/nsa-kesinti/cdp_shot.mjs <url> <out.png> [--below 900] [--width 1100] [--h1 "css selector"]
import { spawn } from "node:child_process";
import { writeFile, mkdtemp } from "node:fs/promises";
import os from "node:os"; import path from "node:path";
const [url, out, ...rest] = process.argv.slice(2);
const opt = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const BELOW = +opt("--below", 900), WIDTH = +opt("--width", 0), H1 = opt("--h1", "h1");
const MARKS = rest.flatMap((v, i) => (rest[i - 1] === "--mark" ? [v] : []));
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9300 + Math.floor(Math.random() * 400);
const prof = await mkdtemp(path.join(process.env.TMPDIR || os.tmpdir(), "cdp-"));
const ch = spawn(CHROME, ["--headless=new", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "--window-size=1440,2400", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws; for (let k = 0; k < 40; k++) { try { const t = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); const p = t.find((x) => x.type === "page"); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch { } await sleep(250); }
await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const pend = new Map();
ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;
try {
  await send("Page.enable"); await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 2400, deviceScaleFactor: 1.5, mobile: false });
  await send("Page.navigate", { url }); await sleep(9000);
  const CLEAN = `(() => {
    const h0 = document.querySelector(${JSON.stringify(H1)});
    const kill = (el) => el && el.style && !(h0 && (el.contains(h0) || h0.contains(el))) && el.tagName !== "MAIN" && el.tagName !== "ARTICLE" && el.style.setProperty("display", "none", "important");
    document.querySelectorAll("iframe, [id*='google_ads'], [class*='advert'], [class*='ad-slot'], [class*='AdSlot'], [class*='ad-container'], [class*='Ad__'], [id*='taboola'], [class*='taboola'], [class*='outbrain'], [id*='onetrust'], [class*='onetrust'], [class*='consent'], [id*='consent'], [class*='cookie'], [id*='cookie'], [role='dialog'], [class*='newsletter'], [class*='paywall'], [class*='interstitial'], aside, video").forEach(kill);
    for (const el of document.querySelectorAll("body *")) { const cs = getComputedStyle(el); if (cs.position === "fixed" || cs.position === "sticky") kill(el); }
    document.documentElement.style.overflow = "auto"; document.body.style.overflow = "auto";
    document.querySelectorAll("*").forEach(el => { if (getComputedStyle(el).filter.includes("blur")) el.style.filter = "none"; });
    const h = document.querySelector(${JSON.stringify(H1)}); if (!h) return null;
    window.scrollTo(0, 0);
    const r = h.getBoundingClientRect(); return { x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height, text: h.innerText.slice(0, 200) };
  })()`;
  let box = await ev(CLEAN); await sleep(1500); box = await ev(CLEAN);
  if (!box) throw new Error("no headline element");
  const x = Math.max(0, box.x - 60), y = Math.max(0, box.y - 110), w = Math.min(WIDTH || Math.max(box.w + 160, 780), 1440 - x);
  const marks = await ev(`(() => { const out = []; const phrases = ${JSON.stringify(MARKS)};
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); const nodes = []; let n; while ((n = walker.nextNode())) nodes.push(n);
    for (const ph of phrases) { let hit = null;
      for (const t of nodes) { const i = t.data.indexOf(ph); if (i >= 0 && t.parentElement && t.parentElement.offsetParent !== null) { const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + ph.length); hit = [...r.getClientRects()].map(q => [q.left + scrollX - ${x}, q.top + scrollY - ${y}, q.width, q.height]); break; } }
      out.push({ phrase: ph, rects: hit || [] }); }
    return out; })()`);
  let cy = y, cx = x;
  if (rest.includes("--at-mark")) {   // re-centre the clip on the first found mark (keep its paragraph context)
    const m0 = marks.find((m) => m.rects.length);
    if (m0) { const top = Math.min(...m0.rects.map((r) => r[1])); cy = Math.max(0, y + top - 300); for (const m of marks) m.rects = m.rects.map((r) => [r[0], r[1] - (cy - y), r[2], r[3]]); }
    const lefts = marks.flatMap((m) => m.rects.map((r) => r[0]));
    if (lefts.length) { const minL = Math.min(...lefts); if (minL > 300) { const shift = minL - 260; cx = x + shift; for (const m of marks) m.rects = m.rects.map((r) => [r[0] - shift, r[1], r[2], r[3]]); } }
  }
  const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: cx, y: cy, width: w, height: BELOW, scale: 1 } });
  await writeFile(out, Buffer.from(shot.result.data, "base64"));
  await writeFile(out.replace(/\.png$/, ".json"), JSON.stringify({ url, w, h: BELOW, scale: 1.5, headline: box.text, marks }, null, 1));
  for (const m of marks) if (!m.rects.length) console.warn("  mark not found:", m.phrase);
  console.log("ok", out, JSON.stringify(box.text));
} catch (e) { console.error("fail", url, e.message); process.exitCode = 1; }
finally { ws.close(); ch.kill("SIGKILL"); }
