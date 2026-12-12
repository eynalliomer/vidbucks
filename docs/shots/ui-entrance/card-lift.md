---
name: card-lift
one_line: A UI card rises 24-40 px with a shadow that grows, then settles.
use: Product and app promos.
duration: 0.4-0.6 s
energy: medium
---

# card-lift

## Intent
The growing shadow sells depth; without it the card slides, with it the card lifts.

## Motion core
- translateY 32 px -> 0 and shadow blur 4 -> 24 px together, EASE.out
- content inside arrives 2-3 frames after the card (secondary)

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| distance | 32 px | > 60 px reads as falling in; < 16 px is invisible |
| content lag | 3 f | no lag looks like one picture |

## Pitfalls
- rebuild the UI as vector components, never a screenshot scaled up
- keep text >= 2.6 % of the short side on phones

## In Vidbucks
`secondary` in `core/src/kits/motion.ts`; promo kits
