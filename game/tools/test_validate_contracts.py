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


class MotionReplayTests(unittest.TestCase):
    """O movimento 0.3.0 refeito em Python, contra valores calculados à mão (LOTE-045-A)."""

    def field(self, commands, ticks, **entity):
        return {"seed": 7, "world": {"width": 20, "height": 20}, "simulation": {"tickRate": 30, "recovery": 30, "reach": 500_000},
                "skills": [], "entities": [{"id": "hero", "x": 5_500_000, "y": 5_500_000, "speed": 5_555_556, **entity}],
                "commands": commands, "ticks": ticks}

    def walk(self, scenario):
        bodies = v.start_bodies(scenario)
        problems, random = v.replay_motion(scenario, bodies, 0, scenario["seed"], scenario["commands"], scenario["ticks"], [])
        return problems, bodies, random

    def result(self, bodies, random, ticks):
        return {"tick": ticks, "random": str(random), "entities": [{"id": name, **body} for name, body in bodies.items()], "events": []}

    def test_one_second_is_exactly_the_speed(self):
        problems, bodies, _ = self.walk(self.field([{"tick": 0, "type": "steer", "entity": "hero", "heading": 0}], 30))
        self.assertEqual((problems, bodies["hero"]["x"], bodies["hero"]["restX"], bodies["hero"]["y"]), ([], 5_500_000 + 5_555_556, 0, 5_500_000))

    def test_there_and_back_is_the_same_point(self):
        for heading in range(256):
            with self.subTest(heading=heading):
                _, bodies, _ = self.walk(self.field([{"tick": 0, "type": "steer", "entity": "hero", "heading": heading},
                                                     {"tick": 17, "type": "steer", "entity": "hero", "heading": (heading + 128) % 256}], 34))
                hero = bodies["hero"]
                self.assertEqual((hero["x"], hero["y"], hero["restX"], hero["restY"]), (5_500_000, 5_500_000, 0, 0))

    def test_the_edge_stops_the_body_and_clears_the_rest(self):
        _, bodies, _ = self.walk(self.field([{"tick": 0, "type": "steer", "entity": "hero", "heading": 128}], 60))
        self.assertEqual((bodies["hero"]["x"], bodies["hero"]["restX"]), (500_000, 0))

    def test_changed_results_are_reported(self):
        scenario = self.field([{"tick": 0, "type": "steer", "entity": "hero", "heading": 20}], 11)
        _, bodies, random = self.walk(scenario)
        good = self.result(bodies, random, 11)
        self.assertEqual(v.check_field(scenario, good), [])
        for key, value in (("x", bodies["hero"]["x"] + 1), ("restY", bodies["hero"]["restY"] + 1), ("heading", 21), ("readyAt", 1)):
            with self.subTest(key=key):
                self.assertEqual(len(v.check_field(scenario, {**good, "entities": [{**good["entities"][0], key: value}]})), 1)
        self.assertTrue(v.check_field(scenario, {**good, "tick": 12}))
        self.assertTrue(v.check_field(scenario, {**good, "random": "8"}))

    def test_acting_before_recovery_is_reported(self):
        early = [{"tick": 0, "type": "use", "entity": "hero", "item": "a"}, {"tick": 29, "type": "use", "entity": "hero", "item": "a"}]
        self.assertEqual(len(self.walk(self.field(early, 40))[0]), 1)
        early[1]["tick"] = 30
        self.assertEqual(self.walk(self.field(early, 40))[0], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
