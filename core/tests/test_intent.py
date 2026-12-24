import copy, io, contextlib, json, types, unittest
from . import _path  # noqa: F401
import gates
import intent as I
import user_profile as P
from .test_user_profile import Base

REQ = "make a 1 minute film about lighthouses like Harbor, no Blender"


def field(value, source="guess", evidence="usual for this", **more):
    return {"value": value, "source": source, "evidence": evidence, **({"if_wrong": "cheap"} if source == "guess" else {}), **more}


def card(**fields):
    F = {"deliverable": field("one 60 s film"), "topic": field("lighthouses", "said", "about lighthouses"), "audience": field("curious adults"),
         "language": field("en", if_wrong="rework"), "duration_s": field(60, "said", "1 minute"), "aspect": field("16:9"),
         "style_reference": field("Harbor", "said", "like Harbor", basis="measure_first"), "renderer": field(["three.js"]), "voice": field("calm narrator"),
         "sound": field("light music, few effects"), "visuals": field("sea, light, charts"), "paid_tools": field("none"), **fields}
    return {"film": "lights", "created": "2030-01-10", "ui": "en", "messages": [REQ], "job": "make_video", "channel": None, "understood": "A one minute film.",
            "steps": ["measure Harbor", "write", "build"], "fields": F, "question": None, "time": None, "approval": None}


class Card(Base):
    def bad(self, c, text): self.assertTrue(any(text in p for p in I.problems(c)), (text, I.problems(c)))

    def test_a_complete_card_holds(self): self.assertEqual(I.problems(card()), [])

    def test_missing_and_unknown_fields(self):
        c = card(); del c["fields"]["voice"]; c["fields"]["mood"] = field("x"); self.bad(c, "voice: missing"); self.bad(c, "mood: not a field")

    def test_invented_quote_is_refused(self): self.bad(card(language=field("fr", "said", "in French")), "the user never wrote")
    def test_quote_ignores_case_and_turkish_i(self):
        c = card(topic=field("IŞIK", "said", "ışık FİLMİ")); c["messages"] = [REQ, "Işık filmi yap"]; self.assertEqual(I.problems(c), [])

    def test_a_guess_says_what_it_costs(self):
        c = card(); del c["fields"]["language"]["if_wrong"]; self.bad(c, "if_wrong")

    def test_money_accounts_publishing_are_never_guessed(self):
        self.bad(card(paid_tools=field("use")), "paid_tools"); self.bad(card(publishing=field("upload it")), "publishing"); self.bad(card(accounts=field("sign in")), "accounts")

    def test_named_style_needs_a_basis(self):
        c = card(); del c["fields"]["style_reference"]["basis"]; self.bad(c, "style_reference")
        c = card(); c["fields"]["style_reference"]["basis"] = "measured:harbor"; self.bad(c, "not in the memory")
        (self.dir / "references").mkdir(exist_ok=True); (self.dir / "references" / "harbor.json").write_text("{}"); self.assertEqual(I.problems(c), [])

    def test_one_question_only_about_a_rebuild(self):
        c = card(); c["question"] = {"field": "language", "text": "English?", "why": "not said"}; self.assertEqual(I.problems(c), [])
        c["question"]["field"] = "sound"; self.bad(c, "ask only about")
        c["question"] = [{}, {}]; self.bad(c, "at most one")

    def test_standing_wish_must_be_honoured_or_overridden(self):
        e = P.add("renderer.x", "no Blender", "never Blender", date="2030-01-01"); self.bad(card(), f"standing wish {e['id']}")
        self.assertEqual(I.problems(card(renderer=field(["three.js"], wishes=[e["id"]]))), [])
        c = card(renderer=field(["Blender"], "said", "with Blender", overrides={e["id"]: "with Blender"})); c["messages"] = [REQ + " ... with Blender"]
        self.assertEqual(I.problems(c), [])
        self.bad(card(renderer=field(["Blender"], overrides={e["id"]: "they would like it"})), "neither honoured")

    def test_profile_source_must_be_in_effect_on_that_day(self):
        e = P.add("sound", "quiet", "quiet please", date="2030-02-01"); c = card(sound=field("quiet", "profile", e["id"])); self.bad(c, "not a standing wish in effect")
        c["created"] = "2030-02-01"; self.assertEqual(I.problems(c), [])
        p = P.propose("voice", "male", "seen twice", date="2030-01-01"); self.bad(card(voice=field("male", "profile", p["id"])), "not a standing wish")

    def test_small_jobs_need_little(self):
        c = card(); c["job"] = "advice"; c["fields"] = {"deliverable": field("an opinion")}; self.assertEqual(I.problems(c), [])

    def test_works_without_a_private_memory(self):
        import brain_memory as M
        from unittest import mock
        with mock.patch.object(M, "_configured", lambda: None):
            self.assertEqual(I.problems(card()), []); self.assertFalse(I.context("x")["private_memory"])


class Approval(Base):
    def test_shown_plan_carries_guesses_cost_and_question(self):
        c = card(); c["question"] = {"field": "language", "text": "English?", "why": "not said"}; t = I.show(c)
        c["fields"]["topic"]["added"] = "a storm night"
        t = I.show(c)
        for w in ("What I understood", "added by me: a storm night", "Why: usual for this", "My guesses", "wrong means a rebuild", "No paid tools", "My one question", "measured first", "no estimate"): self.assertIn(w, t)
        c["ui"] = "tr"; self.assertIn("Anladığım", I.show(c))

    def test_approval_then_change(self):
        c = I.approve(card(), "go"); self.assertTrue(I.ready(c)[0])
        dep, redo = I.change(c, "topic", "harbours", "said", "make it harbours", words="make it harbours instead")
        self.assertEqual(I.ready(c)[0], False); self.assertIn("visuals", dep); self.assertIn("script", redo); self.assertEqual(len(c["history"]), 1)
        with self.assertRaises(I.IntentError): I.approve(c, "ok")
        for n in dep: c["fields"][n].pop("recheck")
        self.assertTrue(I.ready(I.approve(c, "make it harbours instead"))[0])

    def test_a_silent_edit_after_approval_is_noticed(self):
        c = I.approve(card(), "go"); c["fields"]["duration_s"]["value"] = 600; self.assertEqual(I.ready(c), (False, "the card changed after the approval"))

    def test_only_dependents_are_reopened(self):
        c = card(); dep, redo = I.change(c, "sound", "no effects", "said", "no effects", words="no effects"); self.assertEqual((dep, redo), ([], "sound mix only"))

    def test_skip_words(self):
        c = card(); c["messages"] = [REQ + ", just do it"]; self.assertTrue(I.ready(I.approve(copy.deepcopy(c), skip_words="just do it"))[0])
        with self.assertRaises(I.IntentError): I.approve(card(), skip_words="just do it")                  # never written
        with self.assertRaises(I.IntentError): I.approve(copy.deepcopy(c), skip_words="about lighthouses")   # not a skip
        c["fields"]["paid_tools"] = field("use", "said", "just do it")
        with self.assertRaises(I.IntentError): I.approve(c, skip_words="just do it")                        # money always needs a yes

    def test_empty_yes_is_refused(self):
        with self.assertRaises(I.IntentError): I.approve(card(), " ")

    def test_decision_card(self):
        c = card(); D = I.decision_card(c); self.assertEqual(D["topic"]["source"], "USER"); self.assertEqual(D["audience"]["source"], "UNRESOLVED")
        D = I.decision_card(I.approve(c, "go")); self.assertFalse([k for k, v in D.items() if isinstance(v, dict) and v["source"] == "UNRESOLVED"]); self.assertEqual(D["length_minutes"]["value"], 1)


class Gates(Base):
    def check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try: gates.cmd_check(types.SimpleNamespace(dir=str(self.dir))); code = 0
            except SystemExit as e: code = e.code
        return code, out.getvalue()

    def test_without_a_card_nothing_changes(self):
        self.assertEqual(self.check()[0], 1)
        gates.save(self.dir, {g: {"status": "waived"} for g in gates.ORDER}); self.assertEqual(self.check()[0], 0)

    def test_card_opens_all_three(self):
        I.save(self.dir / "intent.json", card()); code, t = self.check(); self.assertEqual(code, 1); self.assertIn("not approved", t)
        I.save(self.dir / "intent.json", I.approve(card(), "go")); code, t = self.check(); self.assertEqual(code, 0); self.assertIn("covered by the intent card", t)

    def test_a_gate_sent_back_stays_closed(self):
        I.save(self.dir / "intent.json", I.approve(card(), "go")); s = {g: {"status": "open"} for g in gates.ORDER}; s["board"]["status"] = "changes"
        gates.save(self.dir, s); code, t = self.check(); self.assertEqual(code, 1); self.assertIn("board (changes)", t)

    def test_changed_card_closes_even_approved_gates(self):
        c = I.approve(card(), "go"); c["understood"] = "Something else."; I.save(self.dir / "intent.json", c)
        (self.dir / "story.json").write_text("{}")
        gates.save(self.dir, {g: {"status": "approved", "hash": gates.story_hash(self.dir)} for g in gates.ORDER}); code, t = self.check(); self.assertEqual(code, 1); self.assertIn("changed after", t)


if __name__ == "__main__":
    unittest.main()
