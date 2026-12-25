#!/usr/bin/env node
// Fetch openly-licensed stock images/videos into public/stock and record the credits.
//   node tools/fetch-stock.mjs --q "american football stadium" --type image --n 3
//   node tools/fetch-stock.mjs --q "football training" --type video --n 2 --source pexels
//   node tools/fetch-stock.mjs --q "city night" --type video --aspect 9:16   (portrait b-roll for Shorts/Reels)
// Sources: openverse (images, no key), wikimedia (images + video, no key),
//          pexels (PEXELS_API_KEY), pixabay (PIXABAY_API_KEY). Everything downloaded is logged in
//          public/stock/credits.json with license + creator + source URL.
import { mkdir, writeFile, readFile } from "node:fs/promises";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

// doctor.mjs --set stores keys in core/.env; load them unless already set in the environment.
const envFile = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", ".env");
if (existsSync(envFile)) {
  for (const line of readFileSync(envFile, "utf8").split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, a, i, arr) => (a.startsWith("--") ? [...acc, [a.slice(2), arr[i + 1] && !arr[i + 1].startsWith("--") ? arr[i + 1] : true]] : acc), []),
);
const q = args.q;
const type = args.type ?? "image";
const n = Number(args.n ?? 3);
const sources = (args.source ?? "all") === "all" ? ["openverse", "wikimedia", "pexels", "pixabay"] : String(args.source).split(",");
const outDir = path.resolve(args.out ?? "public/stock");
const MAX_BYTES = 40 * 1024 * 1024;
// --aspect 16:9 (default) | 9:16 | 1:1 (also landscape|portrait|square): every source is asked for, or filtered to,
// that shape, so vertical films get vertical b-roll instead of a centre crop of a landscape clip.
const ASPECTS = { "16:9": "landscape", landscape: "landscape", "9:16": "portrait", portrait: "portrait", "4:5": "portrait", "1:1": "square", square: "square" };
const orientation = ASPECTS[String(args.aspect ?? "16:9").toLowerCase()];
if (!orientation) { console.error(`unknown --aspect ${args.aspect} (use 16:9, 9:16, 4:5 or 1:1)`); process.exit(1); }
/** true when a w x h asset has the requested shape (square = within 10 %) */
const shapeOk = (w, h) => { if (!w || !h) return true; const r = w / h; return orientation === "landscape" ? r > 1.1 : orientation === "portrait" ? r < 0.9 : r >= 0.9 && r <= 1.1; };
const targetW = orientation === "landscape" ? 1920 : 1080;
const UA = "Vidbucks/2.2 (https://github.com/eynalliomer/vidbucks; open-licence stock fetch)";
if (!q) { console.error('usage: --q "query" [--type image|video] [--n 3] [--aspect 16:9|9:16|1:1] [--source openverse,wikimedia,pexels,pixabay]'); process.exit(1); }

const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40);
const strip = (s = "") => s.replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim();
const getJson = async (url, headers = {}) => {
  const r = await fetch(url, { headers: { "User-Agent": UA, ...headers } });
  if (!r.ok) throw new Error(`${r.status} ${url.slice(0, 80)}`);
  return r.json();
};

// Each finder returns [{url, title, creator, license, licenseUrl, pageUrl, ext, source}]
const transcoded = (u0) => { const u = u0.split("?")[0], m = u.match(/^(https:\/\/upload\.wikimedia\.org\/wikipedia\/commons)\/(\w\/\w\w)\/(.+)$/); if (!m) return [u0]; const [, base, dir, name] = m; return [`${base}/transcoded/${dir}/${name}/${name}.720p.vp9.webm`, `${base}/transcoded/${dir}/${name}/${name}.480p.vp9.webm`]; };
const finders = {
  async openverse() {
    if (type !== "image") return [];
    const d = await getJson(`https://api.openverse.org/v1/images/?q=${encodeURIComponent(q)}&license_type=commercial&aspect_ratio=${{ landscape: "wide", portrait: "tall", square: "square" }[orientation]}&page_size=${n * 3}`);
    return d.results.filter((r) => shapeOk(r.width, r.height)).map((r) => ({
      url: r.url, title: r.title, creator: r.creator ?? "unknown", license: `CC ${r.license.toUpperCase()} ${r.license_version ?? ""}`.trim(),
      licenseUrl: r.license_url, pageUrl: r.foreign_landing_url, ext: path.extname(new URL(r.url).pathname) || ".jpg", source: `openverse/${r.source}`,
    }));
  },
  /** Commons keeps web-sized transcodes of every video: 720p, then 480p, then the original */
  async wikimedia() {
    const filetype = type === "video" ? "video" : "bitmap";
    const d = await getJson(
      `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=${encodeURIComponent(q + " filetype:" + filetype)}&gsrlimit=${n * 3}&prop=imageinfo&iiprop=url|extmetadata|size|mime&iiurlwidth=1920&format=json`,
    );
    return Object.values(d.query?.pages ?? {}).filter((p) => shapeOk(p.imageinfo?.[0]?.width, p.imageinfo?.[0]?.height)).map((p) => {
      const ii = p.imageinfo?.[0];
      const m = ii?.extmetadata ?? {};
      return {
        url: type === "video" ? transcoded(ii.url)[0] : ii.thumburl ?? ii.url, alt: type === "video" ? [...transcoded(ii.url).slice(1), ii.url] : [], title: p.title.replace(/^File:/, ""), creator: strip(m.Artist?.value) || "unknown",
        license: m.LicenseShortName?.value ?? "unknown", licenseUrl: m.LicenseUrl?.value ?? "", pageUrl: ii.descriptionurl, ext: type === "video" ? ".webm" : path.extname(p.title) || ".jpg", source: "wikimedia",
      };
    });
  },
  async pexels() {
    const key = process.env.PEXELS_API_KEY;
    if (!key) return [];
    if (type === "video") {
      const d = await getJson(`https://api.pexels.com/videos/search?query=${encodeURIComponent(q)}&per_page=${n * 2}&orientation=${orientation}`, { Authorization: key });
      return d.videos.filter((v) => shapeOk(v.width, v.height)).map((v) => {
        const f = v.video_files.filter((x) => x.file_type === "video/mp4").sort((a, b) => Math.abs(a.width - targetW) - Math.abs(b.width - targetW))[0];
        return { url: f.link, title: `pexels video ${v.id}`, creator: v.user.name, license: "Pexels License", licenseUrl: "https://www.pexels.com/license/", pageUrl: v.url, ext: ".mp4", source: "pexels" };
      });
    }
    const d = await getJson(`https://api.pexels.com/v1/search?query=${encodeURIComponent(q)}&per_page=${n * 2}&orientation=${orientation}`, { Authorization: key });
    return d.photos.filter((p) => shapeOk(p.width, p.height)).map((p) => ({ url: p.src.large2x, title: p.alt || `pexels photo ${p.id}`, creator: p.photographer, license: "Pexels License", licenseUrl: "https://www.pexels.com/license/", pageUrl: p.url, ext: ".jpg", source: "pexels" }));
  },
  async pixabay() {
    const key = process.env.PIXABAY_API_KEY;
    if (!key) return [];
    if (type === "video") {
      const d = await getJson(`https://pixabay.com/api/videos/?key=${key}&q=${encodeURIComponent(q)}&per_page=${Math.max(6, n * 4)}`);
      return d.hits.filter((v) => shapeOk(v.videos.medium?.width, v.videos.medium?.height)).map((v) => ({ url: (v.videos.large?.url || v.videos.medium.url), title: v.tags, creator: v.user, license: "Pixabay Content License", licenseUrl: "https://pixabay.com/service/license-summary/", pageUrl: v.pageURL, ext: ".mp4", source: "pixabay" }));
    }
    const d = await getJson(`https://pixabay.com/api/?key=${key}&q=${encodeURIComponent(q)}&image_type=photo&orientation=${orientation === "portrait" ? "vertical" : "horizontal"}&per_page=${Math.max(3, n * 2)}`);
    return d.hits.filter((p) => shapeOk(p.imageWidth, p.imageHeight)).map((p) => ({ url: p.largeImageURL, title: p.tags, creator: p.user, license: "Pixabay Content License", licenseUrl: "https://pixabay.com/service/license-summary/", pageUrl: p.pageURL, ext: ".jpg", source: "pixabay" }));
  },
};

// Only licenses that allow commercial reuse (attribution is logged for the ones that need it).
const OK = /(^cc0|public domain|^pd|cc by(-sa)? \d|cc by-sa|cc by |pexels|pixabay|^by(-sa)? )/i;
const NEEDS_ATTRIBUTION = /cc by|^by/i;

await mkdir(outDir, { recursive: true });
const creditsPath = path.join(outDir, "credits.json");
const credits = existsSync(creditsPath) ? JSON.parse(await readFile(creditsPath, "utf8")) : [];
let saved = 0;
for (const s of sources) {
  if (saved >= n) break;
  let found = [];
  try { found = await finders[s](); } catch (e) { console.warn(`[${s}] ${e.message}`); continue; }
  console.log(`[${s}] ${found.length} candidates`);
  for (const c of found) {
    if (saved >= n) break;
    if (!OK.test(c.license) || /nc|nd/i.test(c.license.replace(/(cc by)/i, ""))) continue; // skip NonCommercial / NoDerivs
    try {
      let r = await fetch(c.url, { headers: { "User-Agent": UA } });
      for (const u of c.alt ?? []) { if (r.ok) break; r = await fetch(u, { headers: { "User-Agent": UA } }); }
      if (!r.ok) { console.warn(`  skip ${c.title}: HTTP ${r.status}`); continue; }
      const buf = Buffer.from(await r.arrayBuffer());
      if (buf.length > MAX_BYTES || buf.length < 5000) { console.warn(`  skip ${c.title}: ${(buf.length / 1e6).toFixed(1)} MB`); continue; }
      const name = `${slug(q)}-${credits.length + 1}${c.ext.toLowerCase()}`;
      await writeFile(path.join(outDir, name), buf);
      credits.push({ file: name, query: q, type, aspect: orientation, ...c, attribution: NEEDS_ATTRIBUTION.test(c.license), fetchedAt: new Date().toISOString().slice(0, 10) });
      console.log(`  saved ${name}  (${c.license}, ${c.creator.slice(0, 40)})`);
      saved++;
    } catch (e) { console.warn(`  skip: ${e.message}`); }
  }
}
await writeFile(creditsPath, JSON.stringify(credits, null, 2));
console.log(`done: ${saved}/${n} saved -> ${outDir}`);
if (saved) console.log("attribution lines (paste into the video description when 'attribution: true'):\n" + credits.slice(-saved).filter((x) => x.attribution).map((x) => `- "${x.title}" by ${x.creator} (${x.license}) ${x.pageUrl}`).join("\n"));
