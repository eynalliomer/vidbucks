---
name: bar-grow-settle
one_line: Bars grow from the axis with an overshoot of 3-6 % and settle.
use: Comparisons, rankings.
duration: 0.8-1.4 s
energy: medium
---

# bar-grow-settle

## Intent
The small overshoot gives weight; without it bars look like they were drawn by a spreadsheet.

## Motion core
- grow with a back-out or spring (motion_curve.py can measure a reference's)
- stagger by rank, biggest last when it is the punchline

## Parameters
| parameter | typical | how it feels when you change it |
|---|---|---|
| overshoot | 4 % | > 8 % wobbles; 0 % feels dead |
| stagger | 60-90 ms | longer and the eye waits |

## Pitfalls
- a source line is mandatory; 'Illustrative data' when it is not real
- value labels arrive after the bar settles, not during

## In Vidbucks
DataRace kit, BoardFilm `number` and `ratio` shots
