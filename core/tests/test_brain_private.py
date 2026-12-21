import json, os, pathlib, tempfile, unittest
from unittest import mock
from . import _path  # noqa: F401
from .test_brain_memory import card


class PrivateMemory(unittest.TestCase):
    """the public demo memory (knowledge/memory/) is read-only unless asked; a private folder comes from env or config"""
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False); self.env.start()
        for k in ("VIDBUCKS_MEMORY", "VIDBUCKS_MEMORY_DEMO"): os.environ.pop(k, None)
        import importlib, brain_memory; self.M = importlib.reload(brain_memory)
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.env.stop(); self.tmp.cleanup()

    def no_config(self):
        return mock.patch.object(self.M, "_configured", lambda: None)

    def test_demo_memory_refuses_writes(self):
        with self.no_config():
            self.assertTrue(self.M.is_demo())
            with self.assertRaises(self.M.PublicMemory): self.M.save_film(card("x"))
            with self.assertRaises(self.M.PublicMemory): self.M.guard("approve")

    def test_demo_reads_still_work(self):
        with self.no_config():
            self.assertIsInstance(self.M.films(), list)

    def test_demo_override_allows(self):
        with self.no_config(), mock.patch.object(self.M, "_write", lambda p, o: None):
            os.environ["VIDBUCKS_MEMORY_DEMO"] = "1"
            self.M.guard("x")                                   # no raise

    def test_env_folder_is_private(self):
        os.environ["VIDBUCKS_MEMORY"] = self.tmp.name
        self.assertFalse(self.M.is_demo())
        self.M.save_film(card("x")); self.assertTrue((pathlib.Path(self.tmp.name) / "films" / "x.json").exists())

    def test_config_file_path_relative_to_repo(self):
        cfg = pathlib.Path(self.tmp.name) / "repo"; (cfg / ".vidbucks").mkdir(parents=True)
        (cfg / ".vidbucks" / "config.json").write_text(json.dumps({"memory": "../mem"}), encoding="utf-8")
        with mock.patch.object(self.M, "ROOT", cfg):
            self.assertEqual(self.M._configured(), (cfg / ".." / "mem").resolve())


if __name__ == "__main__":
    unittest.main()
