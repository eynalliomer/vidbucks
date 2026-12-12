---
name: one-size-leads
one_line: One text size leads each frame; a second size at most.
use: Any title, lower third, card.
duration: per frame
energy: n/a
---

# one-size-leads

## Intent
Three stacked sizes (kicker, title, body) read as a slide. One lead size plus one support size reads as design.

## Motion core
- lead size >= 1.6x the support size
- kicker and body never on screen together: split them over time

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| size ratio | 1.6-2.2 | < 1.4 the two sizes fight; > 3 the support vanishes on a phone |
| tiers per frame | <= 2 | slide_check.py flags 3+ |

## Pitfalls
- all-caps kicker counts as its own tier
- a logo with text inside is a tier too

## In Vidbucks
`slide_check.py` (tiers), cards.py
