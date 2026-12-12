---
name: hard-cut-default
one_line: Most changes are plain cuts; special transitions are saved for act changes.
use: Every film.
duration: 0 f
energy: n/a
---

# hard-cut-default

## Intent
A special transition at every change is the strongest slideshow tell. Cuts are invisible; save the effect for meaning.

## Motion core
- cut on motion or on a word boundary
- one special transition per act change, one 'wow' per film

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| special share | <= 20 % of changes | slide_check.py flags one non-cut kind at >= 85 % of changes |
| cut point | on an action or a word | a cut in silence on a still frame is felt |

## Pitfalls
- dissolves between unrelated pictures read as PowerPoint
- a whip pan needs motion blur on both sides or it is a jump

## In Vidbucks
`core/src/kits/transitions.tsx`, `slide_check.py`
