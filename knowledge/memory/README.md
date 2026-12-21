# Director brain memory

What Vidbucks has made, how, for which channel, and what the user approved. Plain JSON (no media). Written by the tools,
read by the director brain (`skills/vidbucks-director-brain`).

**This folder is the PUBLIC DEMO memory** of an open repository: 13 backfilled draft films so a fresh clone has something
to start from. The tools only read it. Your own memory (film cards hold the script, the plan, your notes and approvals,
the channel identity) belongs in a PRIVATE folder - best a private git repository, so every machine shares it:

```bash
git clone <your private memory repo> ../vidbucks-memory     # next to this repository
node bin/vidbucks.mjs config set memory ../vidbucks-memory   # per machine; .vidbucks/ is git-ignored
```
or set `VIDBUCKS_MEMORY=<folder>`. To seed it, copy this folder's contents into it once. Every write into this demo
folder (`add-film`, `approve`, `revise`, rounds, lessons, gaps) is refused unless `VIDBUCKS_MEMORY_DEMO=1`; the inventory
(read from the code, nothing private) is rebuilt wherever the memory is. Commit and push the private repository after a
session, like any other repository.

| Path | Written by | What |
|---|---|---|
| `films/<film>.json` | `brain_backfill.py`, the brain skill | film card: input, lines + meanings, edit plan, kits, gates, revisions, status, `rounds` (one per render, `brain_report.py`; outcome pending -> approved / published / revised / dropped / superseded) |
| `references/<slug>.json` | `brain_backfill.py --reference` | a reference's edit DNA (pace, transitions, look, motion) |
| `cases/<film>.json` | `brain_memory.py approve` | an approved film as a worked case for the next decision |
| `channels/<channel>.json` | `brain_memory.py approve` | the channel identity (styles, hook layout, entrances, cameras, beat tempo) |
| `rules.jsonl` | `brain_memory.py revise` | append-only revision evidence; folded into soft / hard / avoid rules |
| `inventory.json` | `brain_inventory.py` (smoke test) | what Vidbucks can build, read from the code |
| `lessons.json` | `brain_lessons.py --write` | derived, rewritten each run: avoid / prefer patterns over >= 3 finished films, kit weaknesses |
| `gaps.jsonl` | the brain skill, `brain_lessons.py` (kit weakness) | what a plan needed that the inventory lacks (the code side's to-do list) |
| `CALIBRATION.md` | measured once, then per channel | the similarity band and why |

Rules: nothing is approved by a tool (approval = the user's word, `brain_memory.py approve <film> --by <who>`); only
approved films are cases, shape the channel identity and count in the similarity band; a revision teaches only when its
outcome is known (approved -> soft rule, a second approved film -> hard; rejected -> avoid).
Every render teaches: `brain_report.py` measures it into a round, the film's fate labels the round, `brain_lessons.py`
turns patterns over >= 3 films into lessons (75 % one sign and 10 points above the overall rate), and `plan_score.py`
charges a plan that repeats an avoid lesson (`history`, -0.05 each, floor 0.7). One fix round per film (`brain_fix.py`).
