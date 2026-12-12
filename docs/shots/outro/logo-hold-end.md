---
name: logo-hold-end
one_line: The film ends on one still, held long enough to read, with the sound's tail.
use: Every branded ending.
duration: 1-2 s
energy: low
---

# logo-hold-end

## Intent
A frozen end frame cut too soon reads as a stall or a mistake; a held final with a sound tail reads as an ending.

## Motion core
- the last move lands >= 1 s before the end
- audio tail (reverb, music resolve) continues under the hold

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| hold | 1.2 s | < 0.8 s and the quality gate's freeze/hook checks complain; > 2.5 s the viewer leaves |
| last move | settles | no motion in the final 1 s except the breath |

## Pitfalls
- a hard audio stop on the last frame sounds cut off
- the logo must be the user's own (logo_prep.py)

## In Vidbucks
LogoReveal kit, `logo_prep.py`
