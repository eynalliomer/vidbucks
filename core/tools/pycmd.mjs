// Resolves the Python command once: VIDBUCKS_PYTHON, then python, then python3 (many systems only have python3).
import { spawnSync } from "node:child_process";
// Python tools started from Node read/write UTF-8 even on a Windows console code page (cp1254 on Turkish systems).
if (process.env.PYTHONUTF8 === undefined) { process.env.PYTHONUTF8 = "1"; process.env.VIDBUCKS_UTF8_DEFAULTED = "1"; } // doctor still reports the user setting
export const PY = (() => {
  for (const c of [process.env.VIDBUCKS_PYTHON, "python", "python3"].filter(Boolean)) {
    const r = spawnSync(c, ["--version"], { encoding: "utf8" });
    if (r.status === 0 && /Python 3\./.test((r.stdout || "") + (r.stderr || ""))) return c;
  }
  return "python";
})();
