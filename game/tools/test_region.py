"""A região explorável (LOTE-045-C) de ponta a ponta, com processos reais.

Uso: python -I -B tools/test_region.py <dotnet> <pasta-de-saída> [--godot]
Deixa em <pasta-de-saída> region-result.json (o percurso, reproduzido no Rea.Headless) para o validador independente e,
para o Godot, o cenário com criaturas paradas e o banco da execução region-persistence.

1. Os arquivos gerados (cenário e manifesto de apresentação) são exatamente os de `make_region.py`, e o manifesto é deste terreno.
2. O cenário respeita o contrato 0.4.0 e o limite de 256 superfícies; o Core o aceita; cada entidade nasce na altura que o
   validador independente calcula; cada obstáculo desenhado é parede (ou saltável) para o Core.
3. Percursos: cada caminho é andado de ponta a ponta no Core, em laço fechado (o teste olha onde o herói está e aponta para o
   próximo ponto), sem travar e sempre no chão; a sessão é reproduzida no Headless, byte a byte.
4. Saves: salvar no ar e retomar na região; o slot da região não carrega no terreno do 045-B (outro cenário).
5. `--godot`: confere os relatórios das suítes `region` e `region-persistence`.
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import test_terrain as terrain  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded  # noqa: E402

GAME = base.GAME
CLIENT = GAME / "client"
SCENARIO = CLIENT / "region-scenario.json"
ART = CLIENT / "region-art.json"
act = flat.act
RESULT = {"op": "result"}


def generated():
    """1. Os arquivos versionados são os que o gerador produz hoje."""
    done = subprocess.run([sys.executable, "-I", "-B", str(GAME / "tools" / "make_region.py"), "--check"], capture_output=True, timeout=300)
    check(done.returncode == 0, f"make_region.py --check: {done.stdout[-400:]!r} {done.stderr[-200:]!r}")
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    manifest = json.loads(ART.read_text(encoding="utf-8"))
    digest = hashlib.sha256(json.dumps(document["terrain"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    check(manifest["terrain"]["sha256"] == digest and manifest["terrain"]["surfaces"] == len(document["terrain"]["surfaces"]),
          "the presentation manifest is not for this terrain")
    check(manifest["contract"] == "rea.region-art" and "props" not in document and "props" not in document["terrain"], "manifest leaked into the Core")
    return document, manifest


def core(dotnet, document, manifest):
    """2. O Core aceita o cenário; as alturas iniciais são as do validador independente; os obstáculos são obstáculos."""
    surfaces = document["terrain"]["surfaces"]
    check(document["version"] == "0.4.0" and 1 <= len(surfaces) <= 256 and document["terrain"]["id"] == "first-steps-valley", "scenario header")
    first = decoded(terrain.host(dotnet, [STATE], scenario=SCENARIO))[0]["state"]
    check(first["terrain"]["id"] == "first-steps-valley" and len(first["terrain"]["surfaces"]) == len(surfaces) and first["world"] == {"width": 56, "height": 56},
          "the first state lacks the geometry")
    for entity in first["entities"]:
        want = contracts.support(document["terrain"], document["physics"], entity["x"], entity["y"])
        check(entity["z"] == want and entity["grounded"], f"{entity['id']} starts at {entity['z']}, independent support says {want}")
    # Todo prop com obstáculo sobe acima do chão sob ele; árvores, lampiões, placa e barraca são parede para o Core (> 1 m).
    for prop in manifest["props"]:
        s = surfaces[prop["surface"]]
        rest = {**document["terrain"], "surfaces": [x for i, x in enumerate(surfaces) if i != prop["surface"]]}
        ground = contracts.support(rest, document["physics"], round(prop["x"] * 1_000_000), round(prop["y"] * 1_000_000))
        check(s["axis"] == "none" and s["h0"] - ground > 0, f"prop {prop['kind']} at {prop['x']},{prop['y']} does not rise above the ground")
        if prop["kind"] in ("pine", "oak", "birch", "lantern", "sign", "tent"):
            check(s["h0"] - ground > 1_000_000, f"{prop['kind']} is not a wall for the Core ({s['h0'] - ground})")


class Session:
    """Um host interativo: uma linha, uma resposta. O percurso em laço fechado precisa ver o estado entre os passos."""

    def __init__(self, dotnet, scenario):
        self.process = subprocess.Popen([dotnet, str(base.HOST), str(scenario)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, env=base.environment())
        self.tick = 0
        self.last = None

    def ask(self, message):
        self.process.stdin.write(json.dumps(message).encode() + b"\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        check(bool(line), "the host closed")
        errors = [e.message for e in terrain.VALIDATOR.iter_errors(json.loads(line))]
        check(not errors, f"schema: {errors[:2]}")
        reply = json.loads(line)
        check(reply["ok"], f"refused: {reply.get('error')}")
        self.last = line
        return reply

    @staticmethod
    def hero(reply):
        return next(e for e in reply["state"]["entities"] if e["id"] == "hero")

    def walk(self, goal, limit=400, batch=3, jump_every=0):
        """Anda até a 0,45 m de `goal`. Devolve os ticks gastos, ou -1 se não chegou."""
        state = self.ask(STATE)
        for spent in range(0, limit, batch):
            hero = self.hero(state)
            dx, dy = goal[0] - hero["x"] / 1_000_000, goal[1] - hero["y"] / 1_000_000
            if math.hypot(dx, dy) < 0.45:
                return spent
            heading = round(math.atan2(dy, dx) / (2 * math.pi) * 256) % 256
            commands = [act(0, "steer", heading=heading)]
            if jump_every and (spent // batch) % jump_every == 0 and hero["grounded"]:
                commands.append(act(0, "jump"))
            state = self.ask({"op": "advance", "from": self.tick, "ticks": batch, "commands": commands})
            self.tick += batch
            check(self.hero(state)["z"] > -2_000_000, "the hero fell out of the world")
        return -1

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=30)
        self.process.stdout.close()
        self.process.stderr.close()


def routes(manifest):
    by_name = {p["id"]: p["points"] for p in manifest["paths"]}
    prado = by_name["trilha-do-prado"]
    junction = min(range(len(prado)), key=lambda k: math.hypot(prado[k][0] - 23.0, prado[k][1] - 37.5))
    return {"trilha-do-prado": prado, "trilha-do-mirante": by_name["trilha-do-mirante"], "volta-do-bosque": prado[:junction] + by_name["volta-do-bosque"]}


def paths(dotnet, manifest, out):
    """3. Cada caminho, de ponta a ponta, no Core."""
    spent = {}
    for name, points in routes(manifest).items():
        session = Session(dotnet, SCENARIO)
        try:
            session.ask(STATE)
            total = 0
            for k in range(1, len(points), 2):
                took = session.walk(points[k])
                check(took >= 0, f"{name}: stuck before point {k} {points[k]}")
                total += took
            took = session.walk(points[-1])
            check(took >= 0, f"{name}: did not reach the end {points[-1]}")
            final = session.hero(session.ask(STATE))
            check(final["grounded"], f"{name}: the hero ended in the air")
            spent[name] = total + took
            if name == "trilha-do-prado":
                # A rampa leva ao topo da mesa (3,0 m), no Core; a sessão inteira é reproduzida no Headless.
                check(abs(final["z"] - 3_000_000) < 50_000, f"{name}: the hero is not on the mesa: z={final['z']}")
                session.ask(RESULT)
                (out / "region-result.json").write_bytes(flat.replay(dotnet, session.last.rstrip(b"\r\n"), out, "region-session", SCENARIO))
        finally:
            session.close()
    # Percurso com saltos pelo meio do prado: nada trava nem cai para fora do mundo.
    session = Session(dotnet, SCENARIO)
    try:
        session.ask(STATE)
        for point in routes(manifest)["trilha-do-prado"][1:12:2]:
            check(session.walk(point, jump_every=4) >= 0, f"jumping walk: stuck before {point}")
    finally:
        session.close()
    print("region paths (ticks):", json.dumps(spent))


def persistence(dotnet, out):
    """4. Salvar no ar, carregar e continuar; o slot da região não carrega no terreno do 045-B."""
    for stale in out.glob("region-saves.db*"):
        stale.unlink()
    db = out / "region-saves.db"
    up = [*flat.advances({0: [act(0, "jump")]}, 6, 3)]
    run = decoded(terrain.host(dotnet, [*up, STATE, {"op": "save", "slot": "region"}, *flat.advances({}, 40, 8, start=6), STATE], scenario=SCENARIO, saves=db))
    midair = terrain.hero(run[len(up)])
    check(not midair["grounded"] and midair["vz"] != 0, f"not in the air: {midair}")
    ended = terrain.hero(run[-1])
    check(ended["grounded"] and ended["vz"] == 0, "the uninterrupted run did not land")
    resumed = decoded(terrain.host(dotnet, [{"op": "load", "slot": "region"}, *flat.advances({}, 40, 8, start=6), STATE], scenario=SCENARIO, saves=db))
    check(terrain.hero(resumed[0]) == midair and terrain.hero(resumed[-1]) == ended and resumed[-1]["state"] == run[-1]["state"], "the resumed run ended elsewhere")
    other = decoded(terrain.host(dotnet, [{"op": "load", "slot": "region"}], scenario=terrain.SCENARIO, saves=db))
    check(other[0]["ok"] is False and other[0]["error"]["code"] == "SAVE_OTHER_SCENARIO", f"the proving ground loaded a region save: {other[0]}")


def static_scenario(out):
    """A região com as criaturas paradas: a previsão do Godot pode ser igual ao Core em todos os ticks."""
    document = json.loads(SCENARIO.read_text(encoding="utf-8"))
    for entity in document["entities"]:
        if entity["kind"] == "creature":
            entity["speed"] = 0
    path = out / "region-static-scenario.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    # LOTE-046-B: o mesmo cenário com a slime-a a 0,85 m do herói, no rumo da trilha (livre de obstáculos), para uma luta de verdade.
    hero = next(e for e in document["entities"] if e["id"] == "hero")
    slime = next(e for e in document["entities"] if e["id"] == "slime-a")
    first = json.loads(ART.read_text(encoding="utf-8"))["paths"][0]["points"][1]
    dx, dy = first[0] - hero["x"] / 1e6, first[1] - hero["y"] / 1e6
    length = math.hypot(dx, dy)
    slime["x"] = hero["x"] + round(0.85 * dx / length * 1e6)
    slime["y"] = hero["y"] + round(0.85 * dy / length * 1e6)
    (out / "region-fight-scenario.json").write_text(json.dumps(document), encoding="utf-8")
    return path


def godot(out):
    """5. O cliente jogou a região (headless) e conferiu desenho, colisão e percurso contra o Core."""
    for name in ("region", "humanoid", "creatures", "region-persistence"):
        report = out / f"godot-{name}.json"
        summary = json.loads(report.read_text(encoding="utf-8"))
        print("godot", name, json.dumps(summary)[:700])
        check(summary["mismatches"] == [], f"{name}: the client differs from the Core: {summary['mismatches'][:3]}")
        check(summary["divergences"] == 0 and summary["compared"] > 0, f"{name}: prediction differs from the Core")
        reply = Path(f"{report}.result").read_bytes().strip()
        check(not list(terrain.VALIDATOR.iter_errors(json.loads(reply))), f"{name}: result schema")
        if name == "region":
            extra = summary["terrain"]
            check(summary["checks"] > 300, "the region suite ran too few checks")
            check(extra["random_ticks"] >= 10_000 and extra["random_divergences"] == 0 and extra["jumps"] > 100, "random inputs")
            check(extra["region_worst_visible"] <= 0.003 and extra["region_worst_collision"] <= 0.003 and extra["region_worst_model"] <= 0.0001,
                  "visual geometry differs from the Core")
            check(extra["region_surfaces"] <= 256 and extra["region_triangles"] <= 60_000 and extra["region_draw_nodes"] <= 80, "visual budget")
        if name in ("region", "humanoid"):   # LOTE-046-A: o personagem animado durante o jogo
            model = summary["humanoid"]
            check(model["frames"] > 0 and model["min_clearance"] >= -0.02, f"{name}: the character's soles went under the ground: {model}")
        if name == "creatures":   # LOTE-046-B: as criaturas animadas
            extra = summary["creatures"]
            check(summary["checks"] > 150 and summary["terrain"]["random_ticks"] >= 3000 and summary["terrain"]["random_divergences"] == 0, "creatures suite ran too little")
            check(extra["categories"] == {"slime-a": "amorph", "slime-b": "amorph", "golem": "humanoid"}, f"categories: {extra['categories']}")
            check(all(t <= 2500 for t in extra["triangles"].values()) and set(extra["triangles"]) == {"amorph", "quadruped", "humanoid"}, f"creature budget: {extra['triangles']}")
            check(all(v <= 0.6 for v in extra["pose_step_worst"].values()), f"creature smoothness: {extra['pose_step_worst']}")
            check(extra["crowd"]["count"] >= 48 and extra["crowd"]["ms_per_frame"] <= 12.0, f"crowd: {extra['crowd']}")
            stats = extra["stats"]
            check(stats["hurt"] >= 4 and stats["defeat"] >= 2 and stats["corpses"] >= 2 and extra["fight_attacks"] >= 1, f"creature events: {stats}")
        if name == "humanoid":
            model = summary["humanoid"]
            check(summary["checks"] > 100 and summary["terrain"]["random_ticks"] >= 3000 and summary["terrain"]["random_divergences"] == 0, "humanoid suite ran too little")
            check(model["triangles"] <= 2500 and model["draw_nodes"] <= 40 and model["pose_step_worst"] <= 0.5 and model["swaps"] == 2, f"humanoid budget or smoothness: {model}")
            check(set(model["states_seen"]) >= {"idle", "run", "jump", "fall"}, f"states seen: {model['states_seen']}")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    static_scenario(out)
    if "--godot" in sys.argv:
        godot(out)
    else:
        document, manifest = generated()
        core(dotnet, document, manifest)
        paths(dotnet, manifest, out)
        persistence(dotnet, out)
    print(f"region{' godot' if '--godot' in sys.argv else ' protocol'}: {base.checks} checks passed")


if __name__ == "__main__":
    main()
