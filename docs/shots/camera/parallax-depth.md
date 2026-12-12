---
name: parallax-depth
one_line: Three depth layers move at different speeds during one slow lateral move.
use: Stills, documents, maps: make a flat picture feel like a space without inventing motion.
duration: 3-6 s
energy: low
---

# parallax-depth

## Intent
Parallax is the cheapest true depth cue. It turns a Ken Burns into a camera move that the slideshow check does not flag, because the layers do not move as one picture.

## Motion core
- background 0.3x, subject 1x, foreground 1.6x of the camera travel
- cut-outs from cutout.py or LayerScene layers
- travel 3-6 % of frame width

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| layer speeds | 0.3 / 1 / 1.6 | equal speeds = a Ken Burns again; > 2.2x foreground tears the picture |
| travel | 4 % | more needs real depth in the source or edges show |
| direction | one way per shot | back-and-forth reads as wobble |

## Pitfalls
- a cut-out with a hard edge looks pasted: feather 1-2 px and add a soft shadow
- never parallax a face split into layers

## In Vidbucks
LayerScene kit (`docs/kits.md`), `cutout.py`
