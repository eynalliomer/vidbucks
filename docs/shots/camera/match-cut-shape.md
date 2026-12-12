---
name: match-cut-shape
one_line: Two shots share one shape at the cut: same position, size and spin.
use: Act changes, before/after, idea A becomes idea B.
duration: cut point
energy: medium
---

# match-cut-shape

## Intent
The eye keeps tracking the shape across the cut, so a big content change feels continuous. Both shots must draw the shape from one shared function.

## Motion core
- one shapeAt(t) function feeds the last frames of A and the first frames of B
- the shape keeps moving through the cut (no stop on either side)

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| shape screen size | 15-40 % of frame | smaller is missed; bigger hides the change |
| motion through the cut | continuous | a pause at the cut kills the match |

## Pitfalls
- matching colour as well as shape makes it look like a dissolve: change colour, keep shape
- test it with the cut strip of review_sheets.py

## In Vidbucks
`core/src/kits/transitions.tsx` (stack / iris kinds)
