---
name: vidbucks-director-brain
description: The director brain - decides the edit of a film by itself, from the script, an optional reference and Vidbucks' memory of what it made and what the user approved. Use it at the PLAN step of every film (reference-to-video, style library, long form, promos) before anything is built, when the user gives a reference to apply to a new topic, and whenever the user approves a film or gives revision notes. It keeps a film free of template feel (no edit pattern repeating every 8-12 s, no AI slop), keeps the channel identity, makes two films of the same channel as alike as their content is (not copies, not strangers), plans only what the inventory can build and learns only from approved results.
---

# vidbucks-director-brain

The agent creates, the code measures. You write candidate edit plans; `plan_score.py` judges them; you never approve
your own plan. You decide by yourself: do not offer the user options for the edit (user-owned decisions stay the user's:
language, voice, claims, money, publishing, final title/thumbnail). Every decision and its reason goes to `DECISIONS.md`.
Memory layout and rules: `knowledge/memory/README.md`. Run the tools from `core/`.

## 1. Inputs and memory (before writing anything)
0. The memory must be the user's PRIVATE one: `node bin/vidbucks.mjs config get` shows `memory` (or `VIDBUCKS_MEMORY` is
   set). If neither is set, the tools only read the public demo and refuse to save: ask the user where their private
   memory is (normally a private repo cloned next to this one) and set it - never save a real film into `knowledge/memory/`.
   Pull it before the film (`git -C <memory> pull`) and commit + push it after.
1. The film folder `videos/<film>/`: `script.txt` (paragraph = line), the channel (ask only if unknown and it matters),
   the reference if any (`knowledge/references/<slug>/`; measure it first with `analyze_reference.py` + `shot_review.py`,
   then `python tools/brain_backfill.py --reference knowledge/references/<slug>/fingerprint.json`).
2. `python tools/brain_text.py meanings videos/<film>/script.txt` - what each line means (number, time, place, compare,
   quote, list, turn, emotion, statement). Correct a wrong tag in your plan's `meaning` field (idioms: "kırk yıl" is not a number).
3. `python tools/brain_memory.py query --channel <channel> --script videos/<film>/script.txt --k 8` - the nearest
   approved films; open their cards in `knowledge/memory/cases/` and read WHY they were made that way.
4. `python tools/brain_memory.py identity <channel>` and `python tools/brain_memory.py rules --channel <channel>`.
5. The inventory: `knowledge/memory/inventory.json` (`vocab` per device slot; kits, shot cards `docs/shots/`, style
   specs `python tools/style_spec.py show <id>`).

## 2. Three candidates (`videos/<film>/plans/cand-1.json` .. `cand-3.json`, format in `tools/brain_plan.py`)
- Make them genuinely different: by mode where the input allows (reference = the reference's edit language on this
  topic; original = what this script asks for; blend), or by structure (where the turns fall, which lines carry the big moves).
- Each beat: the lines it carries, their meaning, the device that SHOWS that meaning (a number counts, a place is mapped,
  a turn earns a visible change), the style, a duration from the narration, and a one-line `why`.
- Breathe: vary beat lengths; a big move is followed by a calmer one; no move comes back within 3 beats; no 3-beat
  sequence twice; special transitions only at real turns.
- Keep the channel identity (`identity_keep`: style family, hook layout, tempo) and change everything the content asks to change.
- `rules_applied`: for every hard and soft rule in scope, its id and HOW this plan applies it. A hard rule you skip
  eliminates the plan.
- A device the inventory lacks: put it in `new_devices` and log it:
  `python -c "import sys; sys.path.insert(0,'tools'); import brain_inventory as I; I.gap('<film>','<meaning>','<wanted>','<note>')"`.
- `python tools/brain_plan.py validate videos/<film>/plans/cand-1.json` for each.

## 3. Judge and pick
`python tools/plan_score.py videos/<film>/plans/cand-*.json --script videos/<film>/script.txt --channel <channel> [--reference <slug>] --json videos/<film>/plans/score.json`
- The winner passes at total >= 0.7 with no elimination. Below that, rewrite the candidates WITH the findings (at most two
  rounds), then take the best and list its open findings in `DECISIONS.md`.
- Copy the winner to `videos/<film>/edit_plan.json`; write to `DECISIONS.md`: winner, total, why it beat the others,
  the band pairs (content vs edit similarity to the channel's films).

## 4. Build, then read what came out (one fix round)
Hand `edit_plan.json` to the route's builder (visuals.json / scenes.json / a kit config: one beat -> one shot). Save the
film card first (section 5, `add-film`), then after EVERY render:
1. `python tools/brain_report.py videos/<film> out/<film>.mp4 --film <film> --render-s <seconds>` - gate (with the
   render rhythm), slide check, sync, readback (does each beat show what it says: the spoken number on screen, a visible
   turn, a map/chart that is a graphic), jury (if `jury.json`), plan score -> one round on the film card.
2. `python tools/brain_fix.py <film>` - the fixes, cheapest first: `free` (a pass on the finished file), `one-render`,
   `paid` (new generated media: only when nothing cheaper fixes it, and say so in `DECISIONS.md`).
3. Apply the free and one-render fixes together, render ONCE more, report it as in 1 (`--fix`).
4. `python tools/brain_fix.py <film> --compare 1 2` - round 2 is kept only if it is not worse on gates, readback and plan
   score; otherwise round 1 stays. No third round: what is still open goes to `DECISIONS.md` for the user.

## 5. Remember (the learning loop)
- Save the card: write `videos/<film>/brain_card.json` (input, lines + meanings, the plan, kits used, gate counts) and
  `python tools/brain_memory.py add-film videos/<film>/brain_card.json`.
- The user approves -> `python tools/brain_memory.py approve <film> --by <who>` (only on the user's explicit approval).
- The user gives notes -> after the revision's outcome is known: `python tools/brain_memory.py revise <film> --note "<one ask>" --outcome approved|rejected [--scope all|channel|genre|style]`
  (one call per ask; scope = how far the note reaches: a channel habit, a genre rule, or everything).
- The film's fate stamps its rounds: approved -> the kept round `approved`, others `superseded`; notes -> `revised`;
  `python tools/brain_memory.py publish <film>` when it goes out; `drop <film> --why "..."` when it is abandoned.
- After every outcome: `python tools/brain_lessons.py --write` - patterns that keep ending in approval or revision across
  >= 3 films become lessons (`knowledge/memory/lessons.json`); `plan_score.py` reads them as its `history` part, and a
  kit whose gate check keeps failing is written to `gaps.jsonl`.
- Never approve, revise as approved or delete memory records on your own initiative.
