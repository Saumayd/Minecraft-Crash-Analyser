import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mc_crash_analyzer import analyze

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "sample_logs")


def load_sample(name):
    with open(os.path.join(SAMPLES_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


class TestAnalyzer(unittest.TestCase):
    def test_fabric_missing_dependency(self):
        result = analyze(load_sample("fabric_missing_dep.txt"))
        self.assertEqual(result["loader"], "fabric")
        self.assertEqual(result["minecraft_version"], "1.20.1")
        self.assertIn("sodium-extra", result["mods"])
        rule_ids = [r["id"] for r in result["matches"]]
        self.assertIn("missing_dependency", rule_ids)

    def test_forge_out_of_memory(self):
        result = analyze(load_sample("forge_oom.txt"))
        self.assertEqual(result["loader"], "forge")
        self.assertEqual(result["loader_version"], "47.2.0")
        self.assertEqual(result["minecraft_version"], "1.19.2")
        rule_ids = [r["id"] for r in result["matches"]]
        self.assertIn("out_of_memory", rule_ids)

    def test_version_mismatch(self):
        result = analyze(load_sample("version_mismatch.txt"))
        self.assertTrue(result["exception_type"].endswith("NoSuchMethodError"))
        rule_ids = [r["id"] for r in result["matches"]]
        self.assertIn("version_mismatch_api", rule_ids)

    def test_no_crash_no_match(self):
        result = analyze("This is not a crash log at all, just some text.")
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["loader"], "unknown")


if __name__ == "__main__":
    unittest.main()
