---
name: word-on-beat
one_line: Key words appear on the exact spoken word, nothing else on screen moves.
use: Kinetic captions, quotes, hooks.
duration: per word
energy: medium
---

# word-on-beat

## Intent
Text that lands with the voice reads as emphasis; text early or late reads as subtitles that broke.

## Motion core
- word in at the word's start time (forced alignment from kit_timing.py), 4-6 frame entrance
- only the new word moves; the rest of the line is still

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| entrance | 5 f | > 8 f lags the voice; < 3 f pops |
| words per line | <= 5 | more and the eye reads ahead of the voice |

## Pitfalls
- Whisper starts words ~0.4 s early: use the default forced alignment, not --whisper
- a word on screen that the voice does not say fails facts/script checks if it is a number

## In Vidbucks
KineticType template, `kit_timing.py`
