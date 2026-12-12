---
name: map-route-draw
one_line: A route draws on with its moving marker; labels arrive behind it.
use: Journeys, supply chains, campaigns.
duration: 2-5 s
energy: medium
---

# map-route-draw

## Intent
The route is the story; drawing it in the time the voice describes it keeps the eye and the ear together.

## Motion core
- path length animated with EASE.inOut over the spoken span
- marker rides the stroke end; place labels after the stroke passes them
- camera follows with a 0.3 s lag (secondary)

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| draw time | = spoken span | shorter and the voice explains an empty map |
| camera lag | 0.3 s | no lag looks glued; > 0.6 s loses the marker |

## Pitfalls
- a route visible ahead of its marker breaks the illusion (StormWorld rule)
- non-scaling strokes or the line thickens with the zoom

## In Vidbucks
GeoMap and ArchiveDoc kits, `board_map.py`
