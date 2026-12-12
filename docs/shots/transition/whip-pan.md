---
name: whip-pan
one_line: A fast pan with directional blur that hides the cut in its middle.
use: Location changes, energetic montages.
duration: 6-10 f
energy: high
---

# whip-pan

## Intent
The cut happens at peak speed, so the eye never sees it. Direction must stay the same across the cut.

## Motion core
- shot A accelerates out (EASE.in), cut at max blur, shot B decelerates in (EASE.out)
- blur strength proportional to speed, only on the fastest 3-4 frames
- a whoosh peaking on the cut frame

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| total | 8 f | longer and the blur is visible as an effect |
| blur | 10-20 px at 1080p | less and the cut shows |

## Pitfalls
- opposite directions on each side read as a bounce
- in vertical video pan vertically or the move is too short

## In Vidbucks
`whip` kind in `core/src/kits/transitions.tsx`
