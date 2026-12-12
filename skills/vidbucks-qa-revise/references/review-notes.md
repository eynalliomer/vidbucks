# Review notes: format, priorities, tests, diagnosis ladder

Loaded on demand by `vidbucks-qa-revise` (the jury and every revision round). Patterns after HyperFrames' review
reference and openmotion's production review (Apache-2.0), adapted to Vidbucks' measured gates.

## One note = one line
`t · where · problem -> change · what stays`

Example: `0:07.4 · lower third · three text sizes stacked -> drop the kicker, title alone · keep the colour and the slide-in`

- **t**: a timecode (or a scene number). A note without a place cannot be checked.
- **where**: the element or region, not "the video".
- **problem -> change**: what is wrong and the concrete move (`docs/moves.md`), in numbers when it is measurable
  ("push 1.03 -> 1.08", "hold 0.3 s -> 0.6 s").
- **what stays**: what the fix must not break (the user's praised parts are locked).

## Priorities instead of a score per note
- **P0**: blocks delivery: a gate FAIL, a wrong fact or number, a broken frame, an object nobody can name (stranger test).
- **P1**: the film works but this costs attention or retention: a weak hook, a slideshow stretch, a timid move, a flat take.
- **P2**: polish: spacing, a 2-frame timing nudge, a colour a little off.
At most three P1 fixes per round, biggest first (the jury's rule). P0s are all fixed.

## Two tests before the score
- **Stranger test**: describe each beat's frame and name every object in it. An object you have to explain ("that blob is
  supposed to be a server") is a P0: replace it with something a stranger names correctly.
- **Pictures-alone test**: mute the film and watch the cut strip (`review_sheets.py`). Does the picture alone carry the
  order of ideas? Where only the voice explains what changed, the picture is decoration: give that beat a visible change.

## Slideshow-feel diagnosis ladder (top to bottom: fix the highest level that fails)
| level | symptom | check | fix |
|---|---|---|---|
| expression | every beat has the same kind of motion | `slide_check.py` (one transition everywhere, Ken Burns only) | give beats their own motion (`docs/shots/`), cut most changes hard |
| structure | beats are a list (feature, feature, feature) | the STORY gate beat table; `docs/shots/rhythm/promo-energy-arc.md` | an arc: open, hero, climb, finale; one wow moment |
| attention | the eye has no place to go | contact sheet: is there one lead element per frame? | one lead size (`docs/shots/type/one-size-leads.md`), dim the rest |
| time | things land and leave at once, or nothing ever lands | `quality_gate.py` settle / life rows | hold landed frames 15-25 f; cut held stills shorter |
| detail | small finish issues | `text_check.py`, `facts_check.py` | P2 notes |

## Calibration
Before scoring, compare the draft with the weak / stronger examples in
`../vidbucks-reference-to-video/references/calibration.md` for the same kind of beat. A score is only honest relative to a
known weak and a known strong version.
