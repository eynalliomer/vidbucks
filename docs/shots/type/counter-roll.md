---
name: counter-roll
one_line: A number counts up to its value with a settle and an underline hit.
use: Stats, prices, years in data films.
duration: 1-1.8 s
energy: medium
---

# counter-roll

## Intent
A counted number feels earned; a number that appears feels asserted. The settle on the final value is what makes it readable.

## Motion core
- count with EASE.out over 70 % of the time, hold the final value >= 0.6 s
- tabular figures so digits do not jump
- the final digit lands with a tick sound

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| count time | 1.2 s | < 0.6 s is a blur; > 2 s viewers stop watching the digits |
| hold | 0.6 s | the settle rule; shorter and it is not read |

## Pitfalls
- a counted number must be said, scripted or sourced: facts_check.py FAILs an unsourced figure
- never count a range or an approximation

## In Vidbucks
Countdown / DataRace kits, `kit_cues.py` ticks
