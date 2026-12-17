"""LOTE-041-R2: rotas de processo sob o supervisor contido.

Uso (da raiz, com o interpretador convencional): <python.org>\\python.exe -I -B history/lot041-r2/probe_routes.py
Perfil de sonda: 300 MiB, 8 processos, 20 s, sem pisos (a sonda dura segundos). Imprime uma linha por rota.
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game" / "tools"))
import contained  # noqa: E402
import test_contained as t  # noqa: E402

STORE = str(t.STORE)
PROFILE = contained.Profile(job_memory_mb=300, processes=8, seconds=20, start_free_mb=0, run_free_mb=0)
PING = "import subprocess; subprocess.run(['cmd.exe','/d','/c','ping -n 3 127.0.0.1 >nul'])"
ROUTES = {
    "conventional root -> cmd -> ping": [sys.executable, "-I", "-c", PING],
    "conventional root, child asks ENABLE_PROCESS_TREE": [sys.executable, "-I", "-c", t.BREAKAWAY, str(ROOT), tempfile.mktemp()],
    "conventional root -> Store python -> cmd": [sys.executable, "-I", "-c", f"import subprocess; subprocess.run([{STORE!r}, '-I', '-c', {PING!r}])"],
    "Store python as root": [STORE, "-I", "-c", PING],
}
for name, args in ROUTES.items():
    try:
        code, out, err, m = contained.run(args, os.getcwd(), PROFILE)
        print(f"{name} | exit {code} | job_processes {m['job_processes']} | seen {m['descendants_seen']} | leftovers {m['leftover_processes']}")
    except contained.Blocked as blocked:
        print(f"{name} | {str(blocked).split(':')[0]}: {str(blocked).split(': ', 1)[1].split(' (')[0]}")
