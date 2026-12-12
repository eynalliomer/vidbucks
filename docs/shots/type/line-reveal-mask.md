---
name: line-reveal-mask
one_line: A line slides up from behind a mask edge, staggered by word.
use: Titles and section openers.
duration: 0.6-1 s
energy: medium
---

# line-reveal-mask

## Intent
The mask gives the entrance a clean edge and a direction; the stagger gives rhythm without flying letters around.

## Motion core
- each word translateY 100 % -> 0 inside an overflow mask, stagger 40-60 ms
- EASE.out, total group <= 0.8 s (staggerAt caps it)

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| stagger | 50 ms | > 90 ms the line reads word by word; < 25 ms it is one block |
| distance | 100 % of line height | less looks like a fade |

## Pitfalls
- descenders clipped by a tight mask: add 15 % padding below the baseline
- a reveal on every line of a paragraph becomes a slideshow

## In Vidbucks
`staggerAt` and `entrance` in `core/src/kits/motion.ts`
