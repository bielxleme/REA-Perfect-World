"""LOTE-041-R1 / P03: reproduz as 28 falhas do Toolkit do LOTE-041 só com a leitura da RAM livre.

Uso (da raiz): python -B game/tools/contained.py python -I -B history/lot041-r1/reproduce_toolkit_floor.py
Roda os 28 testes que falharam em `toolkit-failed-run-lot041.log` duas vezes no mesmo processo:
`available_memory_mb` do processador devolve 1500 MiB (abaixo do piso de 2048) e depois 6000 MiB.
Testes cujo coordenador roda em outro processo não veem a substituição: são marcados como tal.
Não altera o Toolkit.
"""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "toolkit" / "tests")]
from toolkit.batch import processor  # noqa: E402

LOG = Path(__file__).with_name("toolkit-failed-run-lot041.log").read_text(encoding="utf-8", errors="replace")
# 28 entradas no log = 24 testes (um deles com 5 subtestes falhos).
FAILED = sorted({full for full in re.findall(r"^(?:FAIL|ERROR): \S+ \(([^)]+)\)", LOG, re.M)})


def outcome(test_id, free):
    suite = unittest.defaultTestLoader.loadTestsFromName(test_id)
    result = unittest.TestResult()
    with mock.patch.object(processor, "available_memory_mb", return_value=free):
        suite.run(result)
    problems = result.failures + result.errors
    if not problems:
        return "pass", ""
    lines = [l for p in problems for l in p[1].strip().splitlines() if "Error" in l or "BLOCKED" in l or "floor" in l]
    return ("error" if result.errors else "fail"), (lines[-1] if lines else problems[0][1].strip().splitlines()[-1])[:200]


report = []
for test_id in FAILED:
    low, low_detail = outcome(test_id, 1500.0)
    high, high_detail = outcome(test_id, 6000.0)
    report.append({"test": test_id, "free_1500": low, "detail_1500": low_detail, "free_6000": high, "detail_6000": high_detail})
print(json.dumps({"tests": len(report), "results": report}, indent=1, ensure_ascii=False))
