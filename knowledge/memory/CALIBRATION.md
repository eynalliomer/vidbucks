# Similarity band calibration

Built 2026-12-14 by measuring every pair of the 12 ShotFilm style demos in `films/` (NewsFilm excluded: one film).

| measure | min | median | p90 | max |
|---|---|---|---|---|
| content_sim | 0.090 | 0.248 | 0.334 | 0.446 |
| edit_sim | 0.000 | 0.140 | 0.189 | 0.284 |

Pearson(content_sim, edit_sim) = 0.068: no relation, as expected - these demos were each made to show a DIFFERENT style; they are not one channel.

Decisions:
- Different channels: template above `0.25 + 0.45 x content_sim` (0.29-0.45 here; the demos' highest edit_sim is 0.28, so no false alarm).
- Same channel, before it has 3 approved films: band `[0.10 + 0.30 cs, 0.42 + 0.45 cs]` - the design's lower bound (0.30 + 0.45 cs - 0.12) flagged every demo pair as an identity break, which would punish a channel's first films for nothing; the lower bound now flags only clear breaks.
- Same channel with >= 3 approved films: the band is LEARNED from that channel's own pairs (`plan_score.channel_band`: edit_sim = a + b x content_sim, width = max(0.08, 2 x residual sd)). This replaces the default as soon as a real series exists; recalibrate this file when the first series (e.g. KINDRED) is approved.

## Pairs (highest edit similarity first)

| film A | film B | content | edit |
|---|---|---|---|
| galata | shots-piri | 0.334 | 0.284 |
| kehribar | shots-piri | 0.392 | 0.232 |
| galata | kehribar | 0.390 | 0.232 |
| fifties | shots-piri | 0.273 | 0.204 |
| kedi | kehribar | 0.195 | 0.192 |
| kedi | shots-piri | 0.264 | 0.191 |
| culluk | galata | 0.156 | 0.189 |
| enflasyon | kedi | 0.318 | 0.188 |
| galata | kedi | 0.090 | 0.184 |
| enflasyon | kehribar | 0.235 | 0.180 |
| enflasyon | shots-piri | 0.285 | 0.179 |
| deprem | kahve | 0.248 | 0.179 |
| enflasyon | kahve | 0.304 | 0.174 |
| enflasyon | galata | 0.178 | 0.172 |
| deprem | shots-piri | 0.209 | 0.171 |
