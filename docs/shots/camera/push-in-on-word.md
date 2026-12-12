---
name: push-in-on-word
one_line: A slow camera push that lands its last 10 % on the key spoken word.
use: Explainers and talking heads: give one sentence its weight without a cut.
duration: 2-4 s
energy: low-medium
---

# push-in-on-word

## Intent
A push reads as 'this matters'. Timed so the final slow part of the move sits on the stressed word, the viewer's attention arrives with the meaning.

## Motion core
- scale 1.00 -> 1.06-1.12 about the subject, ease-out (EASE.out) so speed falls toward the word
- start 1.5-3 s before the word; the last 10 % of scale happens inside the word
- hold the end scale >= 0.5 s (the settle rule) before the next change

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| end scale | 1.08 | < 1.04 is invisible on a phone; > 1.15 starts to read as a zoom effect, not a camera |
| lead time | 2 s | shorter turns it into a punch; longer than 4 s and nobody feels it start |
| ease | EASE.out | linear reads mechanical; in-out makes the word land mid-motion |

## Pitfalls
- two pushes in a row on the same framing read as a loop: alternate push / hold / cut
- a push on a flat graphic shows its pixels: render the layer at the end scale

## In Vidbucks
`entrance` / `enterK` in `core/src/kits/motion.ts`; footage.py `zoom` per EDL segment
