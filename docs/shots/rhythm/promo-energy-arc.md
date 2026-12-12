---
name: promo-energy-arc
one_line: A promo's energy over time: open, hero, climb, finale.
use: Ads and launches 15-60 s.
duration: whole film
energy: arc
---

# promo-energy-arc

## Intent
A flat-energy promo is a list. A planned arc gives a beginning, a lift and an ending, and tells you where the one wow moment goes.

## Motion core
- brand open 8-12 % (calm, one mark), hero 12-15 % (the product doing its main thing)
- feature climb 55-65 % (2-4 features, each faster than the last, short breathing cards between)
- finale 13-16 % (the big shot, then logo + one line, hold >= 1 s)

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| climb features | 3 | more than 4 and they blur; 1 is not a climb |
| breathing cards | 0.6-1 s | none and the climb is a blur; > 1.5 s breaks the momentum |
| final hold | >= 1 s | shorter and the logo is not read |

## Pitfalls
- the wow moment goes at the start of the finale, not in the climb
- test the arc with the cut-rate curve of analyze_reference (it should rise)

## In Vidbucks
`docs/shots/rhythm/promo-energy-arc.md` (this card), AdSpot kit, gates.py STORY
