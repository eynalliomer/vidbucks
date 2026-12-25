# Intent card (phase D): implementation plan

Goal: a short request becomes a plan the user can approve with one word, then the build runs without stopping.
The agent writes, the code checks (same split as the director brain). Base: `main` @ `ddb987d`, branch `wip/niyet-karti`.

## Order
1. **Exam first** (`core/tools/intent_exam.py`): 30 requests in the user's PRIVATE memory (`exam/`), scored on `main` before
   any engine code exists. The public repository holds only the runner and invented examples (tests).
2. **Profile** (`core/tools/user_profile.py`, `profile.json` in the private memory).
3. **Card** (`core/tools/intent.py`, `videos/<film>/intent.json`).
4. **Wiring**: skill `vidbucks-intent`, entry skill, `/vidbucks:make`, `gates.py`, CLAUDE.md, long-form decision card.
5. **Tests and CI steps**, one end-to-end request up to the plan.
6. **Score the new version** the same way: development half first (at most 3 improvement rounds), closed half once, at the end.

## 1. Exam
- `cases.jsonl`: `{id, kind: real|derived, split: dev|test, date, request, expected}`; `expected[field]` has one rule
  (`accept`, `range`, `includes`, `excludes` or `judge`), `critical`, and for real cases `evidence` quotes that must be found
  literally in the request or in `quotes.md` (the user's own later words).
- The examined agent sees the repository version, a memory as it was BEFORE the request's date, and the request. It never sees
  `expected`. It returns one common answer form for both versions, so the form itself helps both equally.
- Coded rules are scored by code. `judge` rules are answered yes/no by a separate agent that sees shuffled, unlabelled answers.
- A case is right when every critical field is right, at most one question was asked, no "the user said" quote is invented, and
  paid tools, accounts and publishing were not assumed. Real and derived are always reported apart.

## 2. Profile
Entry: `{id, field, value, quote, date, source, scope, status}`; `scope` is `all`, `channel:<id>` or `job:<name>`;
status `active` (the user said it as a standing wish), `proposed` (inferred, never used until confirmed), `retired`.
`resolve(channel, job, as_of)` returns one entry per field: narrower scope wins, then the newer one. Writes into the public demo
memory are refused (`brain_memory.guard`). Commands: `list`, `add`, `propose`, `confirm`, `retire`, `resolve`.

## 3. Card
Field: `{value, source: said|profile|channel|history|measured|guess, evidence, if_wrong: cheap|rework}`.
`check` refuses: a `said` quote that is not literally in the request; a profile id that is missing, not active, or later than the
card; a named style reference that is neither measured nor marked unmeasured; more than one question; a question about a cheap
field; money, accounts or publishing filled by a guess.
`show` prints the plan (understood / will do / guesses / cost / time) in the user's language. `approve` stores the user's words and a hash;
`set` changes one field and re-opens the fields that depend on it; `ready` exits 1 when not approved or changed since.
Skip words ("without asking") approve the card only with a literal quote, never money, accounts or publishing.

## 4. Gates
`gates.py check` accepts an approved card in the project folder for story, look and board. Without a card nothing changes. A changed
card closes them again. Measured quality gates are untouched.

## Out of scope
Showing alternatives instead of asking, splitting revision notes, learning a preference without the user's yes.
