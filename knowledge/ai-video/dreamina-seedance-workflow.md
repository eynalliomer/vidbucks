# Dreamina / Seedance workflow (learned from a user's screen recording, 2026-11-16)

Source: a 3.5-minute screen recording the user supplied (a creator walking through how they make a historical character
POV vlog, "King Louis XIV"). Measured by transcript (Whisper, Turkish) and frame sheets every 2-4 s; prompt text read
from full-resolution frames. Nothing here was run by us yet; costs are the numbers shown on screen that day.

## The pipeline as shown
1. **Plan in a chat with Claude** (one conversation per video): a shot table, a fact-check block, then one prompt per
   shot. Main shots S1..S4 (the character talking to the camera) and B-roll BR1..BR3 (no faces: shoes, workbench,
   corridor), cut order written out (S1 -> BR1 -> S2 (BR2 inside) -> BR3 -> S3 -> S4, total about 1:28).
2. **References first, named once**: a character sheet (`louis_sheet_v1`), a portrait (`louis_portre_v1`), locations
   (`mekan_aynali_salon`, `mekan_yatakodasi`), props (`louis_ayakkabi_v1`) and ONE master voice file
   (`Louis_XIV_v1.mp3`, ~19 s). Every shot row lists which references it uses.
3. **Generate in Dreamina's canvas** (dreamina.capcut.com, "AI canvas"): reference images, the voice file and the
   generated clips sit as nodes on one board, grouped left to right (references -> videos). Each generation node:
   add the references (images, video, audio; up to 50), paste the prompt, then type `@` to bind each `@Image N` in the
   prompt to the right reference (the `@` menu lists the named references, plus Element / Image / Video / Audio).
4. **Same thing in CapCut desktop** when preferred: Media -> Create (AI) -> AI video -> "Multi reference" tab, add
   images and audio ("Add audio"), paste the same prompt, model Dreamina Seedance 2.5.
5. **Assemble** the clips in an editor (CapCut) in the planned order.

## Settings seen on screen
| where | model | aspect / res | length | credits shown |
|---|---|---|---|---|
| canvas | Dreamina Seedance 2.0 Fast | 9:16, 720p, 1 video, multi reference | 15 s (a 15 s video reference attached) | 720 (list 1350) |
| canvas | Dreamina Seedance 2.5 Draft | 9:16, 480p draft, 1 video | - | 600 (list 765) |
| canvas | Dreamina Seedance 2.5 | 9:16, 480p, 1 video | 15 s | 765 |
| CapCut | Dreamina Seedance 2.5 ("30 s clips, per-second control") | 10 s, 720p, fit, x1 | 10 s | 370 |
Options in the settings menu: aspect 21:9 / 16:9 / 4:3 / 1:1 / 3:4 / 9:16; resolution 480p / 720p / 1080p; 1-4 videos per
run. The creator's habit: generate at 480p (draft) to save credits and keep what works; they said a 720p test was also
good. Prices change; always read the number next to the send button before generating.

## Prompt anatomy (one block per shot; English; written for the model, not for people)
- Header line: shot id, role and length ("S1 - Hook: 'I have not said so.' (12 s, 2.5)"), the references used, and the voice file.
- **SETUP**: format and camera first ("Vertical 9:16, 12 seconds, one continuous handheld front-camera selfie vlog shot,
  the phone held by Louis himself at arm's length ... The phone is not visible; his forearm and lace cuff sometimes enter
  the frame edge. Real micro-shake, slightly wide-angle lens, natural skin, warm daylight."), then identity
  ("@Image 1 and @Image 2 are the same man, King Louis XIV, age 48, year 1686: keep his face ... exactly as shown"),
  costume ("Costume C: ... exactly as in @Image 1"), place ("@Image 3 is the Hall of Mirrors ... in morning daylight"),
  blocking and framing ("His face and enormous wig fill the upper part of the vertical frame").
- **TIMELINE**: second ranges with one action each, silent beats marked ("3-6s Silent. The phone tilts smoothly down his
  body to his feet ...", "8-10s Silent. A smug pause ...").
- **DIALOGUE**: a voice direction in brackets ("lively, theatrical baritone with a light elegant French accent, smug and
  playful, never shouting") and each line pinned to its second range ([0-3s] "These red heels?").
- **LOCK**: what must not change for the whole clip: same face as the references, the distinctive teeth and wig, costume
  from first to last frame, one bed in the room, light only from windows and candles, no modern objects, one hand
  always holds the camera, lips in sync with every word, no voice-over, looks at the lens only while speaking, sound =
  his voice + room tone, no music, no subtitles, no on-screen text, no logos.
- B-roll prompts: "Vertical 9:16, no faces visible, no people above the waist", the prop reference, the place reference,
  one camera move, photoreal / cinematic / 24 fps, sound effects only, no music, no subtitles, no text.

## Fact-check block before prompting ("[DOĞRULA]")
Every claim in the dialogue is checked and labelled: a weakly sourced popular story is told AS a story ("That is the
story they tell"), a common belief without a written decree is not called a law, dates are checked against the year of
the vlog (the brother was alive in 1686, so "my brother" is right). This matches our honesty rule: no invented facts.

## How Vidbucks maps onto it (to build when the user sends the reference and the idea)
- Measure the reference channel/video with the reference path and the existing `vidbucks-historical-pov` skill (form,
  shot mix, hook, lengths); write the shot table + fact block + prompts in exactly the blocks above; run
  `words_check.py --prompts` (real-person names, text-inviting words).
- Make the references ourselves where allowed: character sheet and portrait from a generation tool the user has, place
  plates, and the master voice (a 15-20 s Kokoro/other read in the character's voice direction, or the user's own).
- The user generates in their own Dreamina/CapCut account (credits are theirs; we never spend them without a yes per
  run); we can prepare everything to paste and, with their approval, drive the canvas in the browser.
- Assemble the downloaded clips with our tools (order, loudness, captions if wanted, quality_gate, sync_check,
  text_check) instead of only a manual edit.
- Open questions to settle on the first run: the real maximum clip length per model, how strongly the audio reference
  holds the voice across clips, lip-sync quality at 480p draft vs 720p, the credit cost of a full 1:30 episode.

## First run notes (2026-11-16, the user's account)
- Free plan: 500 credits. Seedance 2.5 (Flash / Draft / full) asks for a paid plan, and so does **Seedance 2.0 Mini**
  although its menu entry has no "subscribers only" tag: the send button's hover tooltip says "sadece aboneler" (only
  subscribers) and pressing it opens the plans page. Read that tooltip (hover only) before trusting a model's tag.
  Prices shown: 2.0 Mini 17 credits/s at 720p (15 s = 255). **Seedance 1.0 Fast** (5-10 s, 720p-1080p) shows no
  subscriber tooltip: 95 credits for 5 s; it switches to "first and last frame" mode (the reference image becomes the
  literal first frame) and makes no voice or lip-sync. Choosing a model or a setting costs nothing; switching the model
  cleared the prompt box. Never press anything on the plans/payment page.
- Typing a 2,200-character prompt with simulated keys froze the page for ~30 s but completed; the `@` menu binds a
  reference by its file name (character_v2); avoid newlines (Enter may submit).
- The AI-video page takes references through the browser's File System Access picker (`showOpenFilePicker`), not a file
  input: to attach a local file from automation, put the file in an own hidden input and answer the picker with it.
- Uploaded references are moderated before use: a character sheet resembling a famous real person (Einstein) came back
  **"Onaylanmadı" (not approved)**. Real-person likeness is refused as a reference; do not try to get around it (no
  near-lookalikes). Use an original, clearly fictional character, or the platform's own character tools.

## First finished demo on the free plan (2026-11-16): `exports/relativity-vlog-demo.mp4`, 30 s, 9:16
- Spent 416 of 500 credits: 2 keyframe images with **Seedream 5.0 Flash** (18 credits each; Seedream 5.5 is
  subscribers-only) + 2 x 10 s clips with **Seedance 1.0 Fast** (190 each = 19 credits/s, 720p, 704x1248 at 60 fps).
- Route that works without a subscription: character reference -> keyframe images of the scene WITH the character in
  costume (image model, `@` binding) -> each keyframe is the FIRST FRAME of a silent 1.0 Fast clip with a motion-only
  prompt -> voice (Kokoro), captions, cards, an insert and synthesised sound added by us in `ClipVlog`
  (`src/kits/vlog/ClipVlog.tsx`) -> gates (quality PASS 0 warnings, text PASS; the Dreamina watermark and in-world
  chalk are the only text warnings).
- 1.0 Fast follows motion prompts well (lean-in, swing to the board, point at the clock, jog, flop into a chair, laugh).
  The word "phone" in a selfie prompt made it put a modern smartphone in his hand; "the camera held at arm's length and
  never visible ... no smartphones" kept the second clip clean. No lip sync: the voice is a vlog voice-over with captions.
- With 500 credits the AI picture tops out at ~20 s; the rest of a 30 s short is ours (title card, a still-based insert,
  end card). Downloads keep the visible "Dreamina AI" watermark; the "remove watermarks" switch is an account setting with
  terms attached - leave it to the user.
- The character came from a reference the platform approved; a sheet that resembled a famous person was refused, and the
  name is never used in prompts.
