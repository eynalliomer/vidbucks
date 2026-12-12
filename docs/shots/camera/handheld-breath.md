---
name: handheld-breath
one_line: A tiny, slow, seeded drift that keeps a held frame alive.
use: Long holds in documentary or archive films; a still that must not feel frozen.
duration: any
energy: very low
---

# handheld-breath

## Intent
A held picture in a live film feels like a stall. A sub-pixel breathing drift reads as an operator holding the camera, not as an effect.

## Motion core
- noise-driven x/y drift of 0.3-0.8 % of frame, period 3-6 s, rotation <= 0.2 deg
- same seed per shot, different between shots

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| amplitude | 0.5 % | above 1 % it reads as shake; below 0.2 % the freeze check still sees a still |
| period | 4 s | fast periods read as nervous |

## Pitfalls
- never on text-heavy frames: readers feel the text swim
- combine with a push and the drift should scale down

## In Vidbucks
`core/src/kits/motion.ts` (calm persona)
