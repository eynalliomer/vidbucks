---
name: beat-grid-cuts
one_line: Big changes on the music's downbeats; small changes on beats.
use: Promos, montages, intros.
duration: whole film
energy: medium-high
---

# beat-grid-cuts

## Intent
When the picture and the music agree, the film feels designed. Only the big moments need the downbeat.

## Motion core
- beatmap.py for beats/downbeats, snap moves within 0.15 s
- make_pulse_track.py at BPM = 60*n/T to make the big moments land

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| snap window | 0.15 s | larger and moves jump visibly early/late |
| cuts on beat | 60-80 % | 100 % feels mechanical |

## Pitfalls
- AAC/mux offsets move every hit by about a frame: sync_check.py checkpoint 6
- snapping a word-timed caption breaks lip/voice sync: snap only picture moments

## In Vidbucks
`beatmap.py`, `make_pulse_track.py`
