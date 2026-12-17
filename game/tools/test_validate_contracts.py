"""Testes da leitura numérica exata do validador independente (LOTE-038).

Uso: python -I -B game/tools/test_validate_contracts.py (com REA_PYDEPS apontando as dependências).
"""
import hashlib
import sqlite3
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_contracts as v  # noqa: E402

INT64_MAX = 2 ** 63 - 1


class ExactNumberTests(unittest.TestCase):
    def schema_accepts(self, text):
        raw = (v.ROOT / "fixtures" / "valid" / "walk.json").read_text(encoding="utf-8")
        document = v.loads(raw.replace('"seed": 20261217', f'"seed": {text}'))
        return v.validator("scenario-0.1.schema.json").is_valid(document)

    def test_integral_values_become_int(self):
        for text, value in [("1.0", 1), ("10e-1", 1), ("5E0", 5), ("0.5e1", 5), ("-0.0", 0), ("0e999999999999999999999", 0),
                            ("9223372036854775807", INT64_MAX), ("9223372036854775807.000", INT64_MAX),
                            ("9.223372036854775807e18", INT64_MAX), ("1" + "0" * 30, 10 ** 30)]:
            with self.subTest(text=text):
                self.assertEqual(v.loads(text), value)
                self.assertIs(type(v.loads(text)), int)

    def test_fractions_are_never_rounded(self):
        for text in ["1.5", "1.0000000000000000000000000001", "1.00000000000000000000000000000000000001",
                     "9223372036854775807.5", "1e-400", "1e-99999999999999999999", "0.0000000000000000000000000001"]:
            with self.subTest(text=text):
                self.assertNotIsInstance(v.loads(text), int)

    def test_huge_values_are_out_of_every_range(self):
        for text in ["1e400", "1e99999999999999999999", "-1e400", "1" + "0" * 5000]:
            with self.subTest(text=text[:20]):
                self.assertIn(v.loads(text), (float("inf"), float("-inf")))

    def test_precision_is_exact(self):
        self.assertEqual(v.loads("1.25"), Fraction(5, 4))
        self.assertEqual(v.loads("-12.5e-1"), Fraction(-5, 4))

    def test_schema_verdicts_at_the_int64_limits(self):
        self.assertTrue(self.schema_accepts("9223372036854775807"))
        self.assertTrue(self.schema_accepts("9223372036854775807.0"))
        self.assertFalse(self.schema_accepts("9223372036854775808"))
        self.assertFalse(self.schema_accepts("9223372036854775807.0000000000000000000000001"))
        self.assertFalse(self.schema_accepts("1e400"))
        self.assertFalse(self.schema_accepts("1e-400"))
        self.assertTrue(self.schema_accepts("20261217e0"))

    def test_cube_root_is_exact(self):
        for n in [0, 1, 7, 8, 26, 27, 10 ** 30, 10 ** 300 - 1, 10 ** 300, (10 ** 100 + 7) ** 3, (10 ** 100 + 7) ** 3 - 1]:
            with self.subTest(n=n):
                r = v.icbrt(n)
                self.assertTrue(r ** 3 <= n < (r + 1) ** 3)

    def test_basic_level_thresholds(self):
        self.assertEqual([v.basic_level(x) for x in (0, 99, 100, 799, 800, 2699, 2700)], [1, 1, 2, 2, 3, 3, 4])



class SaveFileTests(unittest.TestCase):
    def database(self, payload, digest):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "s.db"
        connection = sqlite3.connect(path)
        connection.executescript("CREATE TABLE saves(slot TEXT, revision INTEGER, payload BLOB, sha256 TEXT);"
                                 f"PRAGMA application_id = {v.APPLICATION_ID}; PRAGMA user_version = 2;")
        connection.execute("INSERT INTO saves VALUES('a', 1, ?, ?)", (payload, digest))
        connection.commit()
        connection.close()
        return path

    def failures(self, payload, digest):
        return v.check_save_file(self.database(payload, digest), v.save_validator())[0]

    def test_damaged_and_foreign_saves_are_reported(self):
        payload = b'{"contract":"rea.save"}'
        self.assertIn("sha256 differs", self.failures(payload, "0" * 64)[0])
        self.assertIn("does not match", self.failures(payload, hashlib.sha256(payload).hexdigest())[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
