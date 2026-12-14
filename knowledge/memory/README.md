# Director brain memory

What Vidbucks has made, how, for which channel, and what the user approved. Plain JSON in git (no media), shared by
every machine through the repository. Written by the tools, read by the director brain (`skills/vidbucks-director-brain`).

| Path | Written by | What |
|---|---|---|
| `films/<film>.json` | `brain_backfill.py`, the brain skill | film card: input, lines + meanings, edit plan, kits, gates, revisions, status |
| `references/<slug>.json` | `brain_backfill.py --reference` | a reference's edit DNA (pace, transitions, look, motion) |
| `cases/<film>.json` | `brain_memory.py approve` | an approved film as a worked case for the next decision |
| `channels/<channel>.json` | `brain_memory.py approve` | the channel identity (styles, hook layout, entrances, cameras, beat tempo) |
| `rules.jsonl` | `brain_memory.py revise` | append-only revision evidence; folded into soft / hard / avoid rules |
| `inventory.json` | `brain_inventory.py` (smoke test) | what Vidbucks can build, read from the code |
| `gaps.jsonl` | the brain skill | what a plan needed that the inventory lacks (the code side's to-do list) |
| `CALIBRATION.md` | measured once, then per channel | the similarity band and why |

Rules: nothing is approved by a tool (approval = the user's word, `brain_memory.py approve <film> --by <who>`); only
approved films are cases, shape the channel identity and count in the similarity band; a revision teaches only when its
outcome is known (approved -> soft rule, a second approved film -> hard; rejected -> avoid).
