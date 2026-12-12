# Calibration: weak, right-but-flat, stronger

Loaded on demand when planning beats (STORY / LOOK gates) and when the jury scores a draft. For each common beat: the
weak version, the version whose content is right but whose expression is weak, and stronger options, with what to look
for. Pattern after openmotion's director references (Apache-2.0); the examples are written for Vidbucks.

## A hook (first 2 s)
- **Weak**: a title card fades in over a still; the voice starts at 0.8 s.
- **Right but flat**: the subject is on screen, but nothing happens until the voice explains it.
- **Stronger**: frame 1 is the subject DOING the thing the film is about (a hand slams the counter, the number is already
  counting); the voice starts within 0.3 s on the same action.
- **Look for**: `quality_gate.py` hook value; the first-2.5 s strip of `review_sheets.py`.

## A statistic ("revenue grew 73 %")
- **Weak**: the number appears as text in a box, with a stock chart behind it.
- **Right but flat**: the number counts up, but alone, with no comparison.
- **Stronger**: two bars, before and after, the second grows past the first with a small overshoot
  (`docs/shots/data/bar-grow-settle.md`); the number counts to 73 % on the spoken word and holds 0.6 s.
- **Look for**: `facts_check.py` (the figure is said or sourced), the settle row.

## A product feature
- **Weak**: a screenshot zooms in (Ken Burns) while the voice lists the feature.
- **Right but flat**: the UI is rebuilt as vectors, but every element slides in the same way.
- **Stronger**: the cursor performs the feature (`docs/shots/ui-entrance/cursor-guided-tour.md`), the result card lifts
  (`card-lift`), the camera pushes to the changed value after the click.
- **Look for**: `slide_check.py` (Ken Burns share), the pictures-alone test.

## An archival fact ("in 1898 the bridge collapsed")
- **Weak**: the archive photo pans left for 6 s.
- **Right but flat**: the photo has a museum caption, but the move is the same pan as the last three photos.
- **Stronger**: a parallax push into the photo (`docs/shots/camera/parallax-depth.md`) landing on the broken span on
  "collapsed"; the year as a typed label; hold 0.8 s; then a hard cut.
- **Look for**: the year is right (facts check), the move differs from its neighbours (`variety_check.py`).

## An ending
- **Weak**: the last scene cuts to black on the last word.
- **Right but flat**: a logo appears and the file ends 0.4 s later.
- **Stronger**: the final move lands, logo and one line hold >= 1.2 s, the music resolves under it
  (`docs/shots/outro/logo-hold-end.md`).
