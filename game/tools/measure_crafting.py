"""Medição avulsa (LOTE060-A): custo de conferir catálogos sintéticos de receitas perto dos limites. Não faz parte da CI.

Uso, de game/: python -B tools/contained.py <python> -B tools/measure_crafting.py <dotnet> <pasta-temporária>
Cada caso roda num processo próprio, com tempo limitado; uma série para no primeiro estouro. Mede o `validate_crafting.economy` e o
esquema 0.18.0 (Python) e, com os mesmos arquivos, a carga no Core pelo Rea.Headless (inclui a partida do runtime). Só grava na pasta
dada. Precisa do Rea.Headless compilado em Release.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
GAME = TOOLS.parent
LIMIT = 20  # segundos por caso
RECIPES = 64  # o teto do contrato; 4 materiais por receita


def catalog(depth, inputs, made, used_quantity=999, circle=False):
    """RECIPES receitas. Cada uma das `depth` primeiras usa até `inputs` produtos anteriores (cadeia compartilhada), `used_quantity` de
    cada, e rende `made` unidades; as demais repetem o topo. Só o material inicial se compra, e nada fabricado se vende: o cenário é
    válido, a menos que `circle` faça a primeira receita consumir também o topo."""
    document = json.loads((GAME / "fixtures" / "valid" / "crafting-fight.json").read_text(encoding="utf-8"))
    document.update(commands=[], ticks=0)
    plain = next(i for i in document["items"]["entries"] if i["id"] == "slime-gel")
    document["items"]["entries"] += [dict(plain, id=f"m{k}", name=f"M{k}", stack=999) for k in range(RECIPES + 1)]
    document["merchant"]["offers"] = [{"id": "sell-m0", "npc": "peddler", "item": "m0", "buy": 3, "sell": None}]
    recipes = []
    for k in range(1, RECIPES + 1):
        top = min(k, depth)
        used = [f"m{j}" for j in range(max(0, top - inputs), top)]
        if circle and k == 1:
            used.append(f"m{depth}")
        recipes.append({"id": f"r{k}", "npc": "artisan", "when": [], "inputs": [{"item": i, "quantity": used_quantity} for i in used],
                        "output": {"item": f"m{k}", "quantity": made}})
    document["crafting"]["recipes"] = recipes
    return document


def child(path):
    """Um caso no Python: esquema e economia, cada um com o próprio tempo."""
    import validate_contracts as contracts
    import validate_crafting
    document = contracts.load(Path(path))
    schema = contracts.validator("scenario-0.18.schema.json")
    start = time.perf_counter()
    valid = schema.is_valid(document)
    print(json.dumps({"schema": round(time.perf_counter() - start, 3), "valid": valid}), flush=True)
    start = time.perf_counter()
    problems = validate_crafting.economy(document)
    print(json.dumps({"economy": round(time.perf_counter() - start, 3), "problems": len(problems)}), flush=True)


def run(command):
    start = time.perf_counter()
    try:
        done = subprocess.run(command, capture_output=True, timeout=LIMIT)
    except subprocess.TimeoutExpired as expired:
        return None, (expired.stdout or b"").decode(errors="replace"), ""
    return (done.returncode, round(time.perf_counter() - start, 3)), done.stdout.decode(errors="replace"), done.stderr.decode(errors="replace")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    headless = GAME / "src" / "Rea.Headless" / "bin" / "Release" / "net10.0" / "Rea.Headless.dll"
    near = [32, 48, 56, 60, 63, 64]  # perto do teto de receitas
    series = [("plano: 4 materiais comprados", [1], 4, 1, 999, False),
              ("cadeia de 1 material, rende 1", [16, 32, 64], 1, 1, 999, False),
              ("compartilhada de 4, rende 1", [8, 12, 16, 18, 20, 22, 24, *near], 4, 1, 999, False),
              ("compartilhada de 4, rende 999", [8, 10, 12, 14, 16, 18, 20, 22, 24, *near], 4, 999, 999, False),
              ("compartilhada de 4, usa 1, rende 997 (primo)", near, 4, 997, 1, False),
              ("compartilhada de 4, usa 991, rende 997 (primos)", near, 4, 997, 991, False),
              ("compartilhada de 4 fechada em volta (recusado)", near, 4, 999, 999, True)]
    for name, depths, inputs, made, quantity, circle in series:
        stopped = set()
        for depth in depths:
            path = out / f"catalog-{depth}-{inputs}-{made}-{quantity}-{int(circle)}.json"
            path.write_text(json.dumps(catalog(depth, inputs, made, quantity, circle)), encoding="utf-8")
            row = {"series": name, "depth": depth}
            if "python" not in stopped:
                status, text, error = run([sys.executable, "-B", __file__, "--case", str(path)])
                for line in text.splitlines():
                    row.update(json.loads(line))
                if status is None:
                    row["python"] = f"> {LIMIT} s"
                    stopped.add("python")
                elif status[0] != 0:
                    row["python"] = f"exit {status[0]}: {error.strip().splitlines()[-1][:120]}"
                    stopped.add("python")
            if "core" not in stopped:
                status, text, error = run([dotnet, str(headless), str(path)])
                if status is None:
                    row["core"] = f"> {LIMIT} s"
                    stopped.add("core")
                else:
                    row["core"] = status[1]
                    row["coreExit"] = status[0]
                    if status[0] != (2 if circle else 0):  # 2: cenário recusado, o esperado quando há volta
                        row["coreOutput"] = (text + error).strip()[:200]
                        stopped.add("core")
            if len(row) > 2:
                print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--case":
        child(sys.argv[2])
    else:
        main()
