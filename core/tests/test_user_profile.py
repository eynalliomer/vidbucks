import json, os, pathlib, tempfile, unittest
from unittest import mock
from . import _path  # noqa: F401
import brain_memory as M
import user_profile as P


class Base(unittest.TestCase):
    """every test writes into its own private folder"""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = pathlib.Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {"VIDBUCKS_MEMORY": self.tmp.name}); self.env.start(); os.environ.pop("VIDBUCKS_MEMORY_DEMO", None)

    def tearDown(self):
        self.env.stop(); self.tmp.cleanup()


class Profile(Base):
    def test_active_needs_the_users_words(self):
        with self.assertRaises(P.ProfileError): P.add("sound", "quiet", "")
        e = P.add("sound", "quiet", "keep it quiet please", date="2030-01-02"); self.assertEqual((e["id"], e["status"]), ("p001", "active"))

    def test_proposal_is_never_used_until_confirmed(self):
        e = P.propose("voice", "male", "picked it twice", date="2030-01-01"); self.assertEqual(P.resolve(), {})
        with self.assertRaises(P.ProfileError): P.confirm(e["id"], "")
        P.confirm(e["id"], "yes, always", date="2030-01-05")
        self.assertEqual(P.resolve()["voice"]["value"], "male"); self.assertEqual(P.resolve(as_of="2030-01-04"), {})

    def test_narrower_scope_wins_then_newer(self):
        P.add("renderer", "A", "use A", date="2030-01-01"); P.add("renderer", "B", "use B here", scope="channel:sea", date="2029-01-01")
        self.assertEqual(P.resolve()["renderer"]["value"], "A"); self.assertEqual(P.resolve("sea")["renderer"]["value"], "B")
        P.add("renderer", "C", "now C", date="2030-02-01"); self.assertEqual(P.resolve()["renderer"]["value"], "C")
        self.assertEqual(sum(e["status"] == "retired" for e in P.load()["entries"]), 1)

    def test_an_older_wish_does_not_replace_a_newer_one(self):
        P.add("sound", "new", "new words", date="2030-05-01"); P.add("sound", "old", "old words", date="2030-01-01")
        self.assertEqual(P.resolve()["sound"]["value"], "new")

    def test_as_of_shows_what_was_known_then(self):
        a = P.add("tools", "no X", "without X", date="2030-01-01"); P.retire(a["id"], "asked for X", date="2030-01-10")
        self.assertEqual(P.resolve(), {}); self.assertIn("tools", P.resolve(as_of="2030-01-05"))
        self.assertEqual(P.resolve(as_of="2029-12-31"), {}); self.assertEqual(P.resolve(as_of="2030-01-10"), {})

    def test_retired_proposal_was_never_in_effect(self):
        e = P.propose("voice", "x", "guess", date="2030-01-01", quote="some words"); P.retire(e["id"], "no", date="2030-02-01")
        self.assertEqual(P.resolve(as_of="2030-01-15"), {})

    def test_bad_scope_and_date(self):
        for kw in ({"scope": "everyone"}, {"date": "1.1.2030"}):
            with self.assertRaises(P.ProfileError): P.add("sound", "v", "q", **kw)

    def test_channel_is_found_as_a_whole_word(self):
        P.set_channel("deep-sea", ["DeepSeaTV", "sea"], source="test", language="en")
        self.assertEqual(P.channel_of("a new one for deepseatv!"), "deep-sea"); self.assertIsNone(P.channel_of("a film about seasons"))
        P.set_channel("sky", ["skytv"], source="test"); self.assertIsNone(P.channel_of("deepseatv and skytv"))

    def test_demo_memory_refuses_a_profile(self):
        with mock.patch.object(M, "_configured", lambda: None):
            with self.assertRaises(M.PublicMemory): P.add("sound", "v", "q")
            self.assertEqual(P.load()["entries"], []); self.assertFalse((M.DEMO / "profile.json").exists())


if __name__ == "__main__":
    unittest.main()
