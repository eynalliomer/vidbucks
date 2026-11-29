# Quality gate - logo-reveal-demo.mp4

- Duration 13.5 s, 1920x1080 @ 30.0 fps; shots 5 (17.7/min)
- Hook change 2.1, still share 0.81, longest silence 2.1 s, loudness -14.4 LUFS
- Speech coverage -, script adherence -, OCR Apple Vision

## Findings: FAIL 0 · WARN 7 · INFO 7
- **WARN** [audio] loudness -14.4 LUFS (target -16.0) -> ffmpeg loudnorm=I=-16.0:TP=-1.5
- **WARN** [repeats] frozen picture 0:00.0-0:01.6 (1.5 s) -> a frozen end frame reads as a stall; trim or animate
- **WARN** [dead air] silence 0:03.2-0:05.0 (1.8 s) -> fill with a line, ambience or a cut; dead air loses viewers
- **WARN** [dead air] silence 0:07.3-0:09.4 (2.1 s) -> fill with a line, ambience or a cut; dead air loses viewers
- **WARN** [repeats] frozen picture 0:07.3-0:09.0 (1.7 s) -> a frozen end frame reads as a stall; trim or animate
- **WARN** [repeats] shots at 0:04.9 and 0:09.0 share the same framing (corr 1.00) -> change size, angle or lens at the cut (or join them into one take)
- **WARN** [dead air] silence 0:11.7-0:13.5 (1.9 s) -> fill with a line, ambience or a cut; dead air loses viewers
- **INFO** [text] text in the picture 0:02.5-0:04.5: "Vidbucks" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:02.5-0:04.5: "reference in, original out" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:06.5-0:08.5: "Vidbucks" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:06.5-0:06.5: "rererence in, onginal oug" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:07.5-0:08.5: "reference in, original out" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:11.5-0:13.5: "Vidbucks" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'
- **INFO** [text] text in the picture 0:11.5-0:13.5: "reference in, original out" -> blur it (ffmpeg delogo on the box) or regenerate with 'no writing or letters anywhere'

## A human must still check
- voice tone and timing (the gate cannot hear)
- lip sync on talking shots
- does each joke land (watch, do not read)
- character consistency between shots (face, costume)