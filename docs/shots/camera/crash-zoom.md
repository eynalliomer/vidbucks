---
name: crash-zoom
one_line: A 6-10 frame zoom slam into a detail, with a one-frame motion smear.
use: A reveal, a punchline, a 'look at this' moment; once or twice a film.
duration: 0.2-0.4 s
energy: high
---

# crash-zoom

## Intent
Speed itself is the message. It only works if the frames around it are calm, so it is a spice, not a style.

## Motion core
- scale 1 -> 2.5-4 over 6-10 frames, EASE.in for the first half then hard stop
- directional blur only on the 2-3 fastest frames
- a sound hit (whoosh into thud) on the landing frame

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| frames | 8 | < 5 is a flash, not a zoom; > 14 reads as a normal move |
| target scale | 3x | the detail must fill >= 40 % of the frame at landing |
| uses per minute | <= 2 | more and it becomes noise; the slide check counts repeats |

## Pitfalls
- landing off the sound hit by more than a frame reads as a mistake: snap with beatmap.py snap
- zooming into low-res media shows pixels: cut to a sharper insert instead

## In Vidbucks
`speedRamp` in `core/src/kits/motion.ts`; `zoom` kind in `core/src/kits/transitions.tsx`
