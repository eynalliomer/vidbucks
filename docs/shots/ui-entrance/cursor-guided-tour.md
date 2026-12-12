---
name: cursor-guided-tour
one_line: A cursor moves with eased arcs to each feature and clicks with a ripple.
use: Software demos.
duration: 1-2 s per stop
energy: medium
---

# cursor-guided-tour

## Intent
Real cursors move in slightly curved paths and slow before they click; straight constant-speed cursors look robotic.

## Motion core
- curved path (quadratic bezier), EASE.inOut, slow-down in the last 20 %
- click: scale 0.9 for 3 f + a ripple ring
- zoom the camera to the clicked element after the click, not before

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| move time | 0.5-0.9 s | faster and the eye loses it |
| pause before click | 4-6 f | no pause reads as a robot |

## Pitfalls
- clicking on a part of the UI that does not react is the most visible mistake
- cursor above text the voice is reading hides it

## In Vidbucks
promo kits, `cards.py` label
