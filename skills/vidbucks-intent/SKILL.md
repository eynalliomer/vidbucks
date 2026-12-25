---
name: vidbucks-intent
description: Understand a short request the first time. Use for EVERY new request to Vidbucks before any other work (a video, an edit, an analysis, a script, a prompt, an idea, a channel plan), however short or vague ("make one about X", "like Fern", "a new one for my channel"). Writes the intent card, says what will be done, takes ONE approval, then the build runs without stopping. Also when the user says a standing wish ("always", "never", "from now on") or changes the plan mid-build.
---

# vidbucks-intent

The user writes one hurried sentence. Your job: know what they meant, say what you will do, get one yes, finish it.
You write the card, `core/tools/intent.py` checks it. Talk in the user's language.

## 1. Read the request twice
- **What do they want in their hands at the end?** That decides `job`:
  `make_video` a film · `edit_footage` their own footage cut · `analyse` findings, no film · `write_text_or_prompt` a script, title, list, prompt
  they will use themselves · `advice` your opinion or a choice of names · `discuss_first` they say talk first, do not start.
  A question about a video is not an order for a video. "Give me the prompt" is a prompt, not the thing the prompt makes.
- **Two jobs in one sentence:** `job` = the last thing they want delivered; every part is a line in `steps`, in the order they said.
  Research they ask for first is a step, never dropped.
- **Every word they wrote counts.** Numbers, tools, "without X", format, order, device to work on: each lands in a field or a step, with
  their words as evidence. A unit is what they wrote (characters are not words, seconds are not scenes). Typos are read by sense.
- "This", "that one", "in this style": say what it points at (an attachment, the last film, a link). If it is missing, work from
  what is known and say so; it is a question only when the job cannot start without it.
- The words that set this apart from the last request are the point of it. Praise for the last film is not an order to repeat it.

## 2. Look before you decide
`python core/tools/intent.py context --request "<the request>"` gives the channel it names, the standing wishes in effect, that
channel's identity and films, the references already measured, and proposals that are NOT confirmed (do not use them; mention at most one).
No private memory: the card works without it; say once that nothing is remembered yet.
Name the channel yourself (`--channel`) when the sentence means one without its name. A test or demo "for channel X" is a film that
channel could publish, not a film about the test.

## 3. Fill the card (`core/videos/<film>/intent.json`, format in `python core/tools/intent.py --help`)
Order of trust: words of this request > words later in this talk > standing wish (`wishes`) > the channel > earlier films > measured
references > your guess. This request always beats an older wish: put their words in `overrides` and do not argue.
- **One source per value:** `value` holds only what that source says. Anything you add (a scene idea, "local only", a male voice) goes into
  `added`, so the plan never shows your idea as "you said it".
- **Do not leave gaps:** decide what they did not say and mark it `guess` with the reason. `if_wrong: rework` when a wrong guess
  costs a rebuild (language, topic, length, format, style), else `cheap`. No topic given: propose one that fits the channel and the last films.
- **Named style (channel, film, look):** `basis: measured:<slug>` if it is in the memory, else `measure_first` and a step that watches
  and measures its real videos before designing. Never design from what you think that style is.
- **Money, accounts, publishing:** `none` unless they said so in words. Local tools do the work. If the job truly cannot be done without
  a paid tool, `ask` is your one question.
- **Sound and voice** are part of the plan, not a default at the end: write what is heard.
- **Set-up missing** (`needs_setup`): it is step 1 of the plan, with what gets installed, how big, and the voice engine you chose; the one
  approval covers it, so the set-up skill's own questions are already answered.
- A text, prompt, list or advice job stays that size: no film, no render, no production steps.

## 4. At most one question
Ask only about a guess that would mean a rebuild AND that nothing above answers AND where the two readings are about equally likely.
Otherwise decide, show it under "guesses", and let them correct it. Never ask for references, files you can find, or taste.

## 5. Show it, one yes, go
`intent.py check` until it says ok, then paste `intent.py show`.
- Yes in any form: `intent.py approve <card> --words "<their words>"`. A yes with a change: `set` it (`--words`), then approve with the same words.
- They already said not to ask ("just do it"): `approve --skip-words "<those words>"`, still show the plan, start at once.
- `advice`, a short text or prompt: no card file and no approval; answer directly in the size asked for.
- `discuss_first`: talk, end with the card, start nothing.
Then **run to the end.** The approved card opens the story, look and board gates (`gates.py check`); show those sheets as progress, not as
questions. The measured quality gates stay. Stop only for money, an account, publishing, or a plan that cannot be carried out as shown.
Long-form: `intent.py decision-card <card> <dir>/decision-card.json`. The director brain reads the card's values as its input.

## 6. The user speaks again
- **Mid-build change:** `intent.py set` names the fields to look at again and the work to redo; redo only that. Their message is the approval.
- **A standing wish** ("always", "never", "from now on", a complaint about all their videos): `user_profile.py add` with their literal words.
- **A pattern you noticed:** `user_profile.py propose`. It is used only after they confirm; mention one proposal at delivery, not before.
- A wish for this one film goes on the card only.
