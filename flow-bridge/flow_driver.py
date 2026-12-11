#!/usr/bin/env python3
"""flow_driver.py - drive Google Flow from a clean Chrome profile with Playwright (no extension, no debugger banner).

Why: the extension route attaches chrome.debugger and shares the browser with page-modifying extensions; Flow then
sometimes flags "unusual activity". A clean profile driven over the DevTools port with trusted mouse/keyboard input and
human pacing avoids both. One clip at a time: type prompt -> attach characters -> submit -> wait -> download 720p -> next.

  python3 flow_driver.py login                          # opens the clean Chrome; sign in to Flow once by hand
  python3 flow_driver.py run briefs/x.yaml [--only 5,6] [--max-credits 150] [--project URL]

Brief: the same YAML as make_video.py. Per scene optional `refs: [ELIAS, MAYA]` (Flow Characters already in the project);
without it, every character whose NAME appears in the prompt is attached. Clips land in out/<name>/clips/sNN.mp4; when all
exist, out/<name>/<name>.mp4 is assembled with make_video.concat. Stops at Flow's unusual-activity text; a policy refusal
marks that scene failed (credits are refunded by Flow) and moves on.
"""
import argparse, json, os, random, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("FLOW_CDP_PORT", "9339"))
PROFILE = Path(os.environ.get("FLOW_PROFILE", str(Path.home() / ".vidbucks" / "flow-profile")))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
L = {  # Flow UI labels (Turkish UI verified 2026-11-28; English guesses second)
    "prompt": ["Ne oluşturmak istiyorsunuz?", "What do you want to create?"],
    "add": ["İçerik öğelerini istem kutusuna ekle", "Add ingredients to prompt"],
    "search": ["Öğe arayın", "Search items"],
    "insert": ["İsteme ekle", "Add to prompt"],
    "submit": ["Oluşturmaya başla", "Start creating"],
    "download": ["İndir", "Download"],
    "failed": ["Başarısız", "Failed"],
    "unusual": ["Olağan dışı", "unusual activity"],
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def pause(a, b):
    time.sleep(random.uniform(a, b))


def cdp_up():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
        return True
    except Exception:
        return False


def launch_chrome(url="https://flow.google.com/"):
    if cdp_up():
        return
    PROFILE.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([CHROME, f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}", "--no-first-run",
                      "--no-default-browser-check", "--disable-extensions", url],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if cdp_up():
            return
        time.sleep(0.5)
    sys.exit("Chrome did not open its DevTools port")


def by_label(page, key, role=None):
    for name in L[key]:
        loc = page.get_by_role(role, name=name) if role else page.get_by_label(name)
        if loc.count():
            return loc.first
        loc = page.get_by_text(name, exact=True)
        if loc.count():
            return loc.first
    raise RuntimeError(f"not found: {key}")


def human_type(page, text):
    for chunk in re.findall(r".{1,12}", text, flags=re.S):
        page.keyboard.type(chunk, delay=random.uniform(4, 14))


def flow_tab(ctx, project):
    for p in ctx.pages:
        if "flow.google.com/project" in p.url and (not project or p.url.startswith(project)):
            return p
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(project or "https://flow.google.com/", wait_until="domcontentloaded")
    return page


def settings_text(page):
    btn = page.get_by_role("button", name=re.compile("Ayarlar tetikleyicisi|Settings"))
    return btn.first.inner_text().replace("\n", " ") if btn.count() else ""


def apply_settings(page, brief):
    """Video, 16:9, Omni Flash, quality, seconds, x1 in Flow's settings popover (options are role=radio, icon text glued)."""
    if not page.get_by_role("radio").filter(has_text=re.compile(r"x1$")).first.is_visible():
        page.get_by_role("button", name=re.compile("Ayarlar tetikleyicisi|Settings")).first.click()
        pause(0.8, 1.4)
    def radio(text):
        r = page.get_by_role("radio").filter(has_text=re.compile(rf"{re.escape(text)}(info)?$"))
        if r.count() and r.first.get_attribute("aria-checked") != "true":
            bb = r.first.bounding_box()
            page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=6)
            page.mouse.down(); time.sleep(0.07); page.mouse.up(); pause(0.6, 1.0)
    radio("Video")
    radio(brief.get("aspect", "16:9"))
    mb = page.get_by_role("button", name=re.compile("Model ailesi|Model family"))
    if mb.count() and "Omni" not in mb.first.inner_text():
        mb.first.click(); pause(0.6, 1.0)
        page.get_by_role("menuitem").filter(has_text=re.compile("Omni.*Flash", re.I)).first.click(); pause(0.6, 1.0)
    radio(brief.get("quality", "360p"))
    slider = page.get_by_role("slider")
    if slider.count():
        slider.first.focus()
        want = int(brief.get("duration", 8))
        for _ in range(20):
            m = re.search(r"(\d+)\s*sn", settings_text(page)); v = int(m.group(1)) if m else 0
            if v == want:
                break
            page.keyboard.press("ArrowRight" if v < want else "ArrowLeft"); pause(0.15, 0.3)
    radio("x1")
    page.keyboard.press("Escape")
    pause(0.6, 1.0)


def tiles(page):
    """Generated media tiles, newest first: (name, failed?, progress text)."""
    out = []
    for g in page.locator("[role=group]").all():
        name = g.get_attribute("aria-label") or ""
        if not name or g.locator("text=/Karakter|Character/").count() and not g.locator("video, img[alt*='video'], text=/360p|720p/").count():
            continue
        txt = g.inner_text()
        out.append((g, name, any(f in txt for f in L["failed"]), txt))
    return out


def attach(page, name):
    by_label(page, "add", "button").click()
    pause(0.8, 1.5)
    page.keyboard.type(name, delay=40)
    pause(1.2, 2.0)
    page.get_by_text(L["insert"][0], exact=True).or_(page.get_by_text(L["insert"][1], exact=True)).first.click()
    pause(0.6, 1.2)


def wait_new_tile(page, before, timeout=420):
    t0 = time.time()
    while time.time() - t0 < timeout:
        body = page.locator("body").inner_text()
        if any(u.lower() in body.lower() for u in L["unusual"]):
            raise SystemExit("Flow shows an unusual-activity notice: stopping (no retries). Wait 45 min.")
        ts = tiles(page)
        new = [t for t in ts if t[1] not in before]
        if new:
            g, name, failed, txt = new[0]
            if failed:
                return g, name, "failed", txt
            if not re.search(r"%\s*\d|\d+\s*%", txt) and g.locator("video, img").count():
                return g, name, "done", txt
        time.sleep(3)
    return None, None, "timeout", ""


def download_720(page, g, dest):
    g.hover()
    pause(0.4, 0.9)
    g.click(button="right")
    pause(0.5, 1.0)
    page.get_by_role("menuitem", name=re.compile("İndir|Download")).first.click()
    pause(0.5, 1.0)
    with page.expect_download(timeout=240_000) as d:
        page.get_by_role("menuitem", name=re.compile("720p")).first.click()
    d.value.save_as(dest)


def run(args):
    brief = yaml.safe_load(Path(args.brief).read_text(encoding="utf-8"))
    name = brief["name"]
    out = HERE / "out" / name / "clips"
    out.mkdir(parents=True, exist_ok=True)
    chars = [c["name"] for c in brief.get("characters", [])]
    only = {int(x) for x in args.only.split(",")} if args.only else None
    per_clip = int(args.credits_per_clip)
    todo = [s for s in brief["scenes"] if (not only or s["id"] in only) and not (out / f"s{s['id']:02d}.mp4").exists()]
    if len(todo) * per_clip > args.max_credits:
        sys.exit(f"{len(todo)} clips x {per_clip} = {len(todo) * per_clip} credits > --max-credits {args.max_credits}")
    launch_chrome(args.project or "https://flow.google.com/")
    status = {}
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
        ctx = browser.contexts[0]
        page = flow_tab(ctx, args.project)
        page.bring_to_front()
        page.wait_for_load_state("domcontentloaded")
        pause(3, 5)
        st = settings_text(page)
        log("settings:", st)
        want = [brief.get("quality", "360p"), f"{brief.get('duration', 8)} sn", "x1"]
        if not all(w in st for w in want):
            apply_settings(page, brief)
            st = settings_text(page)
            log("settings now:", st)
        if not all(w in st for w in want):
            sys.exit(f"Flow settings are '{st}', expected {want}. Set them once in the window (Video, model, 360p, seconds, x1) and rerun.")
        lock = brief.get("lock", "")
        for sc in todo:
            sid = sc["id"]
            refs = sc.get("refs") or [c for c in chars if re.search(rf"\b{re.escape(c)}\b", sc["prompt"])]
            prompt = (lock + " " + sc["prompt"]).strip() if args.with_lock else sc["prompt"]
            before = {t[1] for t in tiles(page)}
            log(f"scene {sid}: refs={refs}")
            box = page.get_by_role("textbox", name=L["prompt"][0])
            box.first.click()
            pause(0.5, 1.0)
            human_type(page, prompt)
            for r in refs:
                attach(page, r)
            pause(1.0, 2.5)
            by_label(page, "submit", "button").click()
            g, tname, state, txt = wait_new_tile(page, before)
            log(f"scene {sid}: {state} '{tname}'")
            if state == "done":
                dest = out / f"s{sid:02d}.mp4"
                try:
                    download_720(page, g, dest)
                    log(f"scene {sid}: saved {dest.name}")
                except Exception as e:
                    log(f"scene {sid}: download failed ({e}); it stays in Flow, rerun downloads nothing twice")
                    state = "download_failed"
            elif state == "failed":
                log("   Flow:", " ".join(txt.split())[:200])
            status[sid] = state
            pause(8, 20)
    (HERE / "out" / name / "driver_status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")
    clips = [out / f"s{s['id']:02d}.mp4" for s in brief["scenes"]]
    if all(c.exists() for c in clips):
        sys.path.insert(0, str(HERE))
        import make_video as mv
        final = HERE / "out" / name / f"{name}.mp4"
        mv.concat(clips, final, brief.get("lufs", -16), [mv.transition_for(brief, s) for s in brief["scenes"]])
        log("final:", final)
    else:
        log("missing:", [c.name for c in clips if not c.exists()])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login")
    r = sub.add_parser("run")
    r.add_argument("brief")
    r.add_argument("--only")
    r.add_argument("--project")
    r.add_argument("--max-credits", type=int, default=150)
    r.add_argument("--credits-per-clip", default=8)
    r.add_argument("--with-lock", action="store_true", help="prepend the brief's lock text to every prompt")
    a = ap.parse_args()
    if a.cmd == "login":
        launch_chrome()
        print(f"Chrome is open with the clean profile {PROFILE}. Sign in to Flow there, open a project, then run `run`.")
    else:
        run(a)


if __name__ == "__main__":
    main()
