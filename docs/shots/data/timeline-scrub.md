---
name: timeline-scrub
one_line: A camera moves along a dated line; years tick past and stop on the event.
use: History, product timelines.
duration: 2-4 s
energy: medium
---

# timeline-scrub

## Intent
Moving through time is a camera move, not a list of years. The stop is the event.

## Motion core
- speedRamp: fast through the empty years, slow into the event
- year ticks every N years, the event year larger and held

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| ramp slow factor | 0.25 | no ramp reads as a scroll; too slow and it drags |
| hold on event | >= 0.8 s | the settle rule |

## Pitfalls
- every year shown must be right: they are on-screen numbers (facts check)
- do not scroll text faster than ~1 screen per second

## In Vidbucks
`speedRamp` in `core/src/kits/motion.ts`; BoardFilm `timeline`
