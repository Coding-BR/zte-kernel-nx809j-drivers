import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "audit_live_stock.py"
spec = importlib.util.spec_from_file_location("audit_live_stock", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditLiveStockTests(unittest.TestCase):
    def test_classification(self):
        refs = {"map": "a" * 64}
        self.assertEqual(audit.classify(refs, "a" * 64), "MATCH")
        self.assertEqual(audit.classify(refs, "b" * 64), "DIFFERENT")
        self.assertEqual(audit.classify(refs, None), "NOT_AT_PATH")
        self.assertEqual(audit.classify({}, None), "NO_REFERENCE")
        self.assertEqual(audit.classify({"a": "a", "b": "b"}, None), "REFERENCE_CONFLICT")

    def test_parse_requires_all_paths(self):
        paths = {"/a.ko", "/b.ko"}
        self.assertEqual(audit.parse_observations("a" * 64 + " /a.ko\nMISSING /b.ko", paths),
                         {"/a.ko": "a" * 64, "/b.ko": None})
        for value in ("MISSING /a.ko", "MISSING /a.ko\nMISSING /a.ko", "bad /a.ko"):
            with self.assertRaises(ValueError):
                audit.parse_observations(value, paths)

    def test_reference_conflict_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "MICROTASKS.json").write_text('{"stock":{"sha256":"' + "a" * 64 + '"}}',
                                                 encoding="utf8")
            (path / "reconstruction_map.json").write_text('{"stock_sha256":"' + "b" * 64 + '"}',
                                                          encoding="utf8")
            self.assertEqual(audit.classify(audit.reference_hashes(path), "a" * 64),
                             "REFERENCE_CONFLICT")


if __name__ == "__main__":
    unittest.main()
