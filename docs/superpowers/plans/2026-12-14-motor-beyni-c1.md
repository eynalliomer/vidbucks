# Engine brain C-1 (edit memory + style selector) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Vidbucks chooses its own edit plan from the script, a reference and its memory: no template feel inside a film,
similarity to the channel's other films proportional to how similar their content is, the channel identity kept, and
learning only from approved results.

**Architecture:** A file-based memory in `knowledge/memory/` (film cards, reference DNA, rules, cases, channel identity),
a capability inventory generated from the code, an `edit_plan.json` format, a deterministic scorer that measures
candidate plans (periodicity, slop, text fit, similarity band, identity, rules, feasibility), a render-side rhythm check,
and a skill in which the agent writes three candidate plans and lets the scorer pick. The agent creates, the code measures.

**Tech Stack:** Python 3.10+ standard library + numpy (already required), unittest (no new dependency), Remotion/TS untouched.

Design: mybrain `20-projects/vidbucks-gelistirme/process/faz-c1-motor-beyni-tasarim.md` (approved 2026-12-14).

---

## File structure

| File | Responsibility |
|---|---|
| `core/tools/brain_plan.py` | `edit_plan.json` load/validate; device signature of a beat; plan → event timeline |
| `core/tools/brain_memory.py` | memory store + CLI: add-film, add-reference, approve, revise, query, channel-identity, backfill |
| `core/tools/brain_backfill.py` | adapters: ShotFilm `visuals.json`, NewsFilm `shots.json`, `fingerprint.json` → memory records |
| `core/tools/brain_inventory.py` | capability inventory from the code → `knowledge/memory/inventory.json`; `gaps.jsonl` |
| `core/tools/brain_text.py` | line meaning tags (number/place/time/compare/quote/claim/emotion/turn) + content vector |
| `core/tools/plan_score.py` | scores candidate plans; picks the winner; writes a reasoned report |
| `core/tools/rhythm_check.py` | render-side periodicity of edit events; WARN row for quality_gate |
| `core/tests/test_brain_*.py`, `test_plan_score.py`, `test_rhythm_check.py` | unittest suites |
| `skills/vidbucks-director-brain/SKILL.md` | the agent procedure: retrieve → 3 candidates → score → pick → record |
| `knowledge/memory/README.md` | the memory layout and rules |

Conventions: tools are flat files in `core/tools` with a docstring usage block (doc_check reads the manuals);
`encoding="utf-8"` on every text file call (utf8_lint); Python 3.10 syntax (CI compiles on 3.10).

---

### Task 1: Test harness in CI

**Files:** Create `core/tests/__init__.py`, `core/tests/test_harness.py`; Modify `.github/workflows/ci.yml`, `core/tools/smoke.mjs`

- [ ] Step 1: `core/tests/test_harness.py` imports `core/tools` via `sys.path` and asserts `brain_plan` is importable (fails now).
- [ ] Step 2: `python -m unittest discover -s core/tests -v` → FAIL (no module brain_plan).
- [ ] Step 3: add CI step `python -m unittest discover -s core/tests -v` after the style-spec step; smoke runs the same.
- [ ] Step 4: passes after Task 2. Commit with Task 2.

### Task 2: Edit plan format — `brain_plan.py`

Interface:
```python
DEVICE_KEYS = ("layout", "shot_type", "entrance", "transition_in", "camera", "motion")
def load(path) -> dict                       # json, utf-8
def validate(plan) -> list[str]              # human-readable errors; [] = valid
def signature(beat) -> str                   # "layout|entrance|transition_in|camera" (shot_type/motion optional)
def events(plan) -> list[tuple[float, str]]  # (start_s, signature) per beat, cumulative durations
```
Validation rules: `mode` in reference|original|blend; `beats` non-empty; each beat has `lines` (non-empty list),
`meaning`, `device.layout`, `duration_s` > 0, `style`; `reference` required when mode != original.

Tests (`core/tests/test_brain_plan.py`): valid minimal plan → []; missing layout → error names the beat;
mode=reference without reference → error; `events` of 3 beats of 2,3,4 s → starts 0,2,5.

- [ ] write tests → run (FAIL) → implement → run (PASS) → commit `brain: edit plan format and validator`.

### Task 3: Memory store — `brain_memory.py`

Layout under `knowledge/memory/`: `films/<film>.json`, `references/<slug>.json`, `rules.jsonl`, `cases/<film>.json`,
`channels/<channel>.json`, `inventory.json`, `gaps.jsonl`. Root overridable with env `VIDBUCKS_MEMORY` (tests use a temp dir).

Film card schema:
```json
{"film": "kahve", "channel": "vidbucks-demos", "input": {"topic": "...", "reference": null, "mode": "original"},
 "lines": [{"id": 1, "text": "...", "meaning": "number"}],
 "plan": {"beats": [...]}, "kits": ["ShotFilm"], "gates": {"fail": 0, "warn": 3}, "jury": null,
 "revisions": [{"date": "...", "note": "...", "outcome": "approved|rejected|pending"}],
 "status": "draft|approved|published|dropped", "approved_by": null, "updated": "YYYY-MM-DD"}
```
Interface:
```python
def root() -> Path
def save_film(card), load_film(name), films(channel=None) -> list[dict]
def save_reference(dna), load_reference(slug)
def approve(film, by) -> dict      # status approved + writes cases/<film>.json + refreshes channel identity
def revise(film, note, outcome)    # appends revision; outcome approved -> rules.jsonl soft rule with evidence; second evidence -> hard
def rules(scope=None) -> list[dict]
def channel_identity(channel) -> dict   # from approved films: dominant style family, palette roles, fonts, hook layout, tempo range
def query(topic_vec=None, channel=None, reference=None, k=8) -> list[dict]   # nearest approved cases
```
CLI: `python tools/brain_memory.py add-film <card.json> | approve <film> --by <who> | revise <film> --note "..." --outcome approved | query --channel X --k 8 | identity <channel>`.

Tests: temp root; save/load roundtrip; approve writes case + identity; revise approved twice with the same note text →
rule becomes `hard`; revise rejected → rule recorded with `strength: "avoid"`; query returns approved cases only,
same channel first.

- [ ] tests → FAIL → implement → PASS → commit `brain: file memory (films, references, rules, cases, channels)`.

### Task 4: Text meaning — `brain_text.py`

```python
MEANINGS = ("number", "time", "place", "compare", "quote", "claim", "list", "emotion", "turn", "statement")
def meaning(line, lang="") -> str       # rules: digits/number words -> number; year/era words -> time; place cues -> place;
                                        # vs/than/daha/göre -> compare; quotes -> quote; but/ama/fakat at start -> turn ...
def content_vector(lines) -> dict       # {"meanings": {m: share}, "terms": {term: tf-idf-ish weight}, "n": len}
def content_sim(a, b) -> float          # 0..1: 0.5 * meaning-distribution cosine + 0.5 * term cosine
```
Reuses `facts_check.word_numbers/digit_numbers` for numbers and `director_core.era_of` for time.
Tests: TR and EN lines for each meaning; identical scripts sim 1.0; unrelated scripts < 0.3; same topic different words > unrelated.

- [ ] tests → FAIL → implement → PASS → commit `brain: line meanings and content similarity`.

### Task 5: Backfill — `brain_backfill.py`

Adapters:
- `from_visuals(dir)`: `visuals.json` + `timing.json` + `script.txt` (+ `gate.json`) → film card. Beat = line;
  device: layout=`shot`, entrance=`act.direction.enter`, camera=`act.direction.camera`, transition_in = act change ?
  "act-change" : "cut", style=`act.style`; duration from timing line start/end.
- `from_newsfilm(dir)`: `shots.json` → film card (beat = shot, layout = shot kind).
- `dna_from_fingerprint(fp_path)`: fingerprint.json (+ review) → reference DNA (cuts/min, shot length median/p10/p90,
  transition mix, hook, motion/brightness means, method mix if reviewed).
- `backfill(repo)`: walks `core/videos/**`, writes cards with `status: "draft"` (nothing is approved by backfill;
  the user approves) and channel = parent folder (`films` → `vidbucks-demos`); prints what it skipped and why.

Tests: build a tiny visuals.json fixture → card has beats with signatures, durations sum to timing; fingerprint fixture → DNA fields.

- [ ] tests → FAIL → implement → PASS → run on the repo → commit `brain: backfill from existing films`.

### Task 6: Capability inventory — `brain_inventory.py`

Sources: `src/templates/index.tsx` Composition ids; `src/kits/*/` folders; `core/tools/*.py|*.mjs` first docstring line;
`docs/shots/*/*.md` front matter (name, use, energy); `core/styles/specs/*.json` (id, family, signature, three);
`src/kits/transitions.tsx` `TKind` union. Each item: `{kind, id, does, evidence: [films that used it], limits}`;
evidence filled from film cards (`kits`, device values).
`gap(film, meaning, wanted, note)` appends to `gaps.jsonl`. `has(device_value)` answers feasibility for plan_score.
Tests: inventory from the repo lists ≥ 20 tools, the 20 shot cards, 98 style specs, the transition kinds; `has("whip")` true,
`has("hologram-zoom-x")` false.

- [ ] tests → FAIL → implement → PASS → add to smoke → commit `brain: capability inventory and gaps`.

### Task 7: Plan scorer — `plan_score.py`

```python
def flow(plan) -> dict        # autocorr peak over 4-16 s lags of signature events (1 s grid), repeat of same signature
                              # within 3 beats, max count of any 3-gram, duration CV -> score 0..1 + findings
def slop(plan) -> dict        # one transition kind >= 85 %, camera all kenburns, template skeleton, same layout twice in a row
def text_fit(plan, lines) -> dict   # beat meaning vs device layout table (MEANING_LAYOUTS) share
def band(plan, lines, channel_films, same_channel) -> dict  # edit_sim vs content_sim band (design §4)
def identity(plan, identity) -> dict
def rule_fit(plan, rules) -> dict   # hard rule violated -> eliminate
def feasible(plan, inventory) -> dict
def score(plan, ctx) -> dict        # {"total", "parts", "eliminated", "findings": [...]}
def pick(candidates, ctx) -> dict   # best non-eliminated + report
```
Band: `edit_sim` = cosine of signature 1-/2-gram counts (0.6) + style overlap (0.2) + rhythm (median beat, CV) closeness (0.2).
Same channel target `[0.30 + 0.45·cs − 0.12, 0.30 + 0.45·cs + 0.12]`; other channel upper `0.25 + 0.45·cs`.
CLI: `python tools/plan_score.py <candidate1.json> [...] --film <dir> [--channel X] [--json report.json]` → prints the table
and the winner; exit 1 when every candidate is eliminated.
Tests: a plan repeating A,B,C every 3 beats → flow finding "periodic"; varied plan → no finding; all dissolves → slop;
number line shown as photo → text_fit < 1; near-copy of a channel film with different content → band "template";
hard rule `no-kenburns-only` violated → eliminated; unknown device → feasible finding; pick returns the best valid.

- [ ] tests → FAIL → implement → PASS → commit `brain: plan scorer`.

### Task 8: Render rhythm — `rhythm_check.py`

Events from a render: cuts + gradual transitions (analyze_reference detect_cuts/detect_gradual) + motion bursts
(frame-difference peaks > 2.5x median) on a 0.5 s grid; event signature = kind + intensity bucket. Same periodicity
measure as plan_score.flow (shared function `periodicity(events, dt)` in brain_plan.py). quality_gate adds WARN `rhythm`.
Tests: synthetic signature lists (periodic vs varied) through `periodicity`; a synthetic video built with ffmpeg with a
cut every 2 s identical pattern → finding; varied cut gaps → none.

- [ ] tests → FAIL → implement → PASS → hook into quality_gate → commit `brain: render rhythm check`.

### Task 9: Director brain skill + docs

`skills/vidbucks-director-brain/SKILL.md`: inputs; `brain_memory.py query`; read cases, identity, rules, inventory;
label lines (`brain_text.py`); write `plans/cand-1..3.json` (reference / original / blend as the input allows);
`plan_score.py`; on all eliminated rewrite with the report (≤ 2 rounds); write `DECISIONS.md` + `edit_plan.json`;
hand to the build route; after render `rhythm_check`; on the user's approval `brain_memory.py approve`; on notes `revise`.
CLAUDE.md: route row + tools list; `knowledge/memory/README.md`.

- [ ] write docs → doc_check passes → commit `brain: director-brain skill and docs`.

### Task 10: Calibration + exam

Backfill the repo (Task 5); compute `content_sim`/`edit_sim` for every pair of the 12 ShotFilm films; write
`knowledge/memory/CALIBRATION.md` (pairs, where the band sits, any adjustment). Extend the director exam: plan_score
over the gold films' plans as a baseline report.

- [ ] run → write report → commit `brain: band calibration on existing films`.

---

## Self-review against the design

- §3.1 memory → T3, T5; §3.2 inventory + gaps → T6; §3.3 plan format → T2; §3.4 selector → T7 + T9; §4 scoring → T7, render → T8;
  content read-back → T9 (skill step using the film card lines + shot_review of the render; a dedicated tool is C-2 scope);
  §5 learning (approve/revise/hard rules) → T3; §6 errors → T3 (empty memory), T7 (no reference), T6 (gaps);
  §7 tests → every task + T10 calibration. Channel identity → T3. Success = approval → T3 `approve`.
