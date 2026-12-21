#!/usr/bin/env python
"""brain_report.py - every render leaves evidence. One command after a render collects what the existing tools measure
and writes it into the film card as a ROUND (knowledge/memory/films/<film>.json -> rounds[]). Nothing has to be said by
the user for a film to teach something; the round's outcome is filled in later (approve / revise / drop / publish).

Collected (each tool that cannot run leaves {"error": ...}; a partial round is still evidence):
  gate      quality_gate.py report (<render>.qa/report.json; run if missing): FAIL/WARN counts + the check ids that fired
  rhythm    the render rhythm inside the gate report
  slide     slide_check.py: one transition everywhere, Ken Burns share, stacked text tiers
  sync      sync_check.py when the film has timing.json and a narration file
  readback  readback.py: what each beat shows vs what it says (needs edit_plan.json + timing.json)
  jury      <film_dir>/jury.json written by the agent's qa-revise jury (score, P0/P1/P2 notes)
  plan      plan_score.py total and parts of <film_dir>/edit_plan.json
  cost      render seconds (--render-s), round number, whether it is a fix round (--fix)

  python tools/brain_report.py videos/<film> out/<film>.mp4 [--film <name>] [--render-s 312] [--fix] [--kept|--not-kept]
"""
import argparse, json, os, pathlib, subprocess, sys

import brain_memory as BM

HERE = pathlib.Path(__file__).resolve().parent
ALL = ("gate", "slide", "sync", "readback", "jury", "plan")


def _json(p): return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def _gate(render):
    render = pathlib.Path(render)
    rep = render.with_suffix(".qa") / "report.json"
    if not rep.exists():
        subprocess.run([sys.executable, str(HERE / "quality_gate.py"), str(render)], capture_output=True, text=True)
    R = _json(rep)
    checks = [c for c in R.get("checks", []) if c.get("severity") in ("FAIL", "WARN")]
    return {"fail": sum(c["severity"] == "FAIL" for c in checks), "warn": sum(c["severity"] == "WARN" for c in checks),
            "checks": sorted({c.get("check") for c in checks if c.get("check")})}, R.get("rhythm")


def _slide(render):
    import slide_check as SC
    rows, stats = SC.check(str(render))
    return {"findings": [r[1] for r in rows], **stats}


def _sync(film_dir, render):
    t = film_dir / "timing.json"
    audio = next((p for p in (film_dir / "narration.wav", film_dir / "vo.wav") if p.exists()), None)
    if not t.exists() or audio is None: return {"error": "no timing.json + narration in the film folder"}
    r = subprocess.run([sys.executable, str(HERE / "sync_check.py"), "--timing", str(t), "--audio", str(audio), "--video", str(render)], capture_output=True, text=True)
    rows = [l.split(None, 2) for l in r.stdout.splitlines() if l.startswith("  ")]
    return {"pass": r.returncode == 0, "rows": [{"sev": x[0], "check": x[1], "msg": x[2] if len(x) > 2 else ""} for x in rows]}


def collect(film_dir, render, tools=ALL, render_s=None, fix=False, kept=True):
    film_dir, render = pathlib.Path(film_dir), pathlib.Path(render)
    rnd = {"render": render.name, "cost": {"render_s": render_s, "fix": fix}, "kept": kept}
    def safe(name, fn):
        try: return fn()
        except Exception as e: return {"error": f"{type(e).__name__}: {e}"[:300]}
    if "gate" in tools:
        g = safe("gate", lambda: _gate(render))
        if isinstance(g, tuple): rnd["gates"], rnd["rhythm"] = g
        else: rnd["gates"] = g
    if "slide" in tools: rnd["slide"] = safe("slide", lambda: _slide(render))
    if "sync" in tools: rnd["sync"] = safe("sync", lambda: _sync(film_dir, render))
    plan_p, timing_p = film_dir / "edit_plan.json", film_dir / "timing.json"
    if "readback" in tools:
        def rb():
            import readback
            if not plan_p.exists(): return {"error": "no edit_plan.json"}
            return readback.check(str(render), _json(plan_p), _json(timing_p) if timing_p.exists() else None)
        rnd["readback"] = safe("readback", rb)
    if "jury" in tools:
        rnd["jury"] = _json(film_dir / "jury.json") if (film_dir / "jury.json").exists() else {"error": "no jury.json (run the qa-revise jury)"}
    if "plan" in tools:
        def ps():
            import plan_score as PS
            if not plan_p.exists(): return {"error": "no edit_plan.json"}
            plan = _json(plan_p); script = film_dir / "script.txt"
            r = PS.score(plan, PS.load_ctx(str(script) if script.exists() else None, plan.get("channel"), plan.get("reference")))
            return {"total": r["total"], "parts": r["parts"]}
        rnd["plan_score"] = safe("plan", ps)
    return rnd


def record(film, rnd): return BM.add_round(film, rnd)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film_dir"); ap.add_argument("render"); ap.add_argument("--film"); ap.add_argument("--render-s", type=float)
    ap.add_argument("--fix", action="store_true"); ap.add_argument("--not-kept", action="store_true")
    a = ap.parse_args()
    rnd = record(a.film or pathlib.Path(a.film_dir).name, collect(a.film_dir, a.render, render_s=a.render_s, fix=a.fix, kept=not a.not_kept))
    g = rnd.get("gates") or {}
    print(f"round {rnd['round']}: gates fail {g.get('fail')} warn {g.get('warn')} {g.get('checks')}; "
          f"readback {(rnd.get('readback') or {}).get('summary', rnd.get('readback'))}; plan {(rnd.get('plan_score') or {}).get('total')}")


if __name__ == "__main__":
    BM.cli(main)
