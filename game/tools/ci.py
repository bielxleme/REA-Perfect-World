"""Integração contínua local. Uso: python -B game/tools/ci.py [--reproducible]

Variáveis: REA_DOTNET (dotnet.exe do SDK de global.json), REA_PYDEPS (pasta com
tools/requirements.lock instalado por `pip install --target`) e, opcionais, REA_PYTHON e REA_GODOT
(godot.exe 4.7.2; sem ele o cliente gráfico fica como SKIP declarado).
Cada etapa roda sozinha, no perfil Econômico.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contained  # noqa: E402

GAME = Path(__file__).resolve().parent.parent
# Um único nó do MSBuild: mais nós passam da cota de processos do perfil Econômico (LOTE-040).
RESTORE_FLAGS = ["-m:1", "-nodeReuse:false"]
BUILD_FLAGS = ["-c", "Release", "--nologo", "-m:1", "-nodeReuse:false", "-p:UseSharedCompilation=false"]
ASSEMBLIES = ("Rea.Core", "Rea.Contracts", "Rea.Headless", "Rea.Persistence", "Rea.SaveTool", "Rea.SimLab", "Rea.SimTool", "Rea.ClientHost")
PROJECTS = 11
steps = []


def step(name, args, cwd=GAME, expected=0, show=True):
    code, out, err, measures = contained.run(args, cwd)
    steps.append({"step": name, "exit": code, **measures})
    print(f"== {name}: exit {code} {measures}")
    if show or code != expected:
        print(contained.text(out + err).strip()[-4000:])
    if code != expected:
        raise SystemExit(f"CI failed at {name}")
    # LOTE-048-B: o Godot pode sair com 0 depois de um erro de script que abortou parte de uma suíte.
    if b"SCRIPT ERROR" in out + err:
        raise SystemExit(f"CI failed at {name}: script error in the output")
    return out


def dll(root, project, folder="src"):
    return root / folder / project / "bin" / "Release" / "net10.0" / f"{project}.dll"


def digests(root):
    return {name: hashlib.sha256(dll(root, name).read_bytes()).hexdigest() for name in ASSEMBLIES}


def main():
    # Saída redirecionada no Windows usa cp1252: caractere fora dela não pode derrubar a CI.
    sys.stdout.reconfigure(errors="backslashreplace")
    dotnet = os.environ.get("REA_DOTNET") or shutil.which("dotnet")
    python = os.environ.get("REA_PYTHON") or getattr(sys, "_base_executable", None) or sys.executable
    if contained.packaged_path(python):  # LOTE-041-R2: a contenção de um interpretador da Store não é garantida
        print(f"BLOCKED: {python} is a packaged (Store) interpreter; set REA_PYTHON to a conventional one")
        sys.exit(75)
    os.environ.update({
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1", "TESTINGPLATFORM_TELEMETRY_OPTOUT": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
        "DOTNET_CLI_USE_MSBUILD_SERVER": "0", "MSBUILDDISABLENODEREUSE": "1", "DOTNET_gcServer": "0",
        "DOTNET_ROOT": str(Path(dotnet).parent),
    })

    version = contained.text(step("sdk", [dotnet, "--version"])).strip()
    step("restore", [dotnet, "restore", "Rea.slnx", "--locked-mode", "--disable-parallel", *RESTORE_FLAGS])
    # Um projeto por vez (LOTE-040): a listagem da solução inteira abre nós do MSBuild além da cota
    # de processos do perfil Econômico. A soma dos relatórios é conferida como antes.
    projects = re.findall(r'<Project Path="([^"]+)"', (GAME / "Rea.slnx").read_text(encoding="utf-8"))
    report = {"problems": [], "projects": []}
    for project in projects:
        listing = step(f"vulnerabilities {Path(project).stem}", [dotnet, "list", project, "package", "--vulnerable",
                                                                 "--include-transitive", "--format", "json"], show=False)
        part = json.loads(listing)
        report["problems"] += part.get("problems", [])
        report["projects"] += part.get("projects", [])
    # Auditoria que não alcançou a fonte ou não listou todos os projetos não vale como "sem alertas".
    if report.get("problems") or len(report.get("projects", [])) != PROJECTS:
        raise SystemExit(f"CI failed: vulnerability audit incomplete: {report.get('problems')}")
    vulnerable = [package["id"] for project in report["projects"]
                  for framework in project.get("frameworks", [])
                  for kind in ("topLevelPackages", "transitivePackages")
                  for package in framework.get(kind, []) if package.get("vulnerabilities")]
    if vulnerable:
        raise SystemExit(f"CI failed: vulnerable packages {sorted(set(vulnerable))}")
    print("vulnerable packages: none")
    step("build", [dotnet, "build", "Rea.slnx", "--no-restore", "--no-incremental", *BUILD_FLAGS])
    step("tests", [dotnet, dll(GAME, "Rea.Core.Tests", "tests")])
    step("persistence-tests", [dotnet, dll(GAME, "Rea.Persistence.Tests", "tests")])
    step("simlab-tests", [dotnet, dll(GAME, "Rea.SimLab.Tests", "tests")])
    # LOTE-041-R3: sem fuga proposital real (o processo fugido não teria controle de recursos
    # independente); as fugas são cobertas pelos testes com sistema simulado.
    step("contained-tests", [python, "-I", "-B", "tools/test_contained.py"])
    step("validator-tests", [python, "-I", "-B", "tools/test_validate_contracts.py"])

    with tempfile.TemporaryDirectory(prefix="rea-ci-") as temp:
        temp = Path(temp)
        results = []
        for scenario in ("walk", "battle", "field", "terrain-field", "region-walk", "behaviour-fight", "combat-fight", "abilities-fight", "items-fight", "loot-fight", "drops-fight", "world-fight", "quests-fight", "vitality-fight"):  # contratos 0.1.0 a 0.13.0 (e a região do 045-C)
            runs = []
            for number in (1, 2):
                out = step(f"headless-{scenario}-{number}", [dotnet, dll(GAME, "Rea.Headless"), f"fixtures/valid/{scenario}.json"], show=False)
                path = temp / f"{scenario}-run{number}.json"
                path.write_bytes(out)
                runs.append(path)
            if runs[0].read_bytes() != runs[1].read_bytes():
                raise SystemExit(f"CI failed: two processes gave different results for {scenario}")
            results += runs
        for name in ("leaves-world", "v2-not-enough-energy", "v3-attack-too-soon", "v4-jump-in-the-air", "v4-overlapping-entities",
                     "v6-cast-through-a-wall", "v6-attack-not-known", "v7-on-cooldown", "v7-effect-with-code", "v8-no-room-to-unequip", "v8-level-too-low", "v8-more-than-fits",
                     "v9-inventory-full", "v9-drop-out-of-reach", "v9-nothing-to-collect", "v9-unknown-drop",
                     "v10-unknown-drop", "v10-fetch-without-room", "v11-capacity-below-reservation",
                     "v12-npc-on-an-entity", "v12-talk-out-of-reach", "v12-condition-not-met", "v12-claim-nothing-pending",
                     "v13-no-unlocked-haven", "v13-haven-on-an-npc", "v13-defeated-hero-acts"):
            out = step(f"headless-rejects-{name}", [dotnet, dll(GAME, "Rea.Headless"), f"fixtures/invalid/{name}.json"], expected=2)
            rejected = temp / f"rejected-{name}.json"
            rejected.write_bytes(out)
            results.append(rejected)
        saves = temp / "saves"
        step("interruption", [python, "-I", "-B", "tools/test_interruption.py", dotnet, saves])
        results += [saves / "resume.json", saves / "interrupted.db", saves / "migrated.db", saves / "converted.db"]
        # B5: protocolo do cliente, replay no Headless e, com REA_GODOT, o cliente Godot headless.
        client = temp / "client"
        step("client-end-to-end", [python, "-I", "-B", "tools/test_client.py", dotnet, client])
        results.append(client / "client-result.json")
        # LOTE-045-A: protocolo 0.3.0, sessão de 15 min em tempo simulado, migração de saves.
        field = temp / "field"
        step("spatial-end-to-end", [python, "-I", "-B", "tools/test_spatial.py", dotnet, field])
        results += [field / "field-result.json", field / "field-saves.db"]
        # LOTE-045-B: protocolo 0.4.0, salvar no ar, migração do espaço plano para o terreno.
        terrain = temp / "terrain"
        step("terrain-end-to-end", [python, "-I", "-B", "tools/test_terrain.py", dotnet, terrain])
        results += [terrain / "terrain-result.json", terrain / "terrain-saves.db", terrain / "terrain-migration.db"]
        # LOTE-045-C: a região explorável (gerador determinístico conferido, caminhos andados no Core, saves, replay).
        region = temp / "region"
        step("region-end-to-end", [python, "-I", "-B", "tools/test_region.py", dotnet, region])
        results += [region / "region-result.json", region / "region-saves.db"]
        # LOTE-046-C: comportamento das criaturas no Core (protocolo 0.5.0), replay, saves no meio dos estados, migração, carga.
        behaviour = temp / "behaviour"
        step("behaviour-end-to-end", [python, "-I", "-B", "tools/test_behaviour.py", dotnet, behaviour])
        results += [behaviour / "behaviour-result.json", behaviour / "behaviour-saves.db", behaviour / "behaviour-migration.db"]
        # LOTE-047-A: ciclo de ataque no Core (protocolo 0.6.0): fases, ordens, saves no meio do golpe, migração, carga.
        combat = temp / "combat"
        step("combat-end-to-end", [python, "-I", "-B", "tools/test_combat.py", dotnet, combat])
        results += [combat / "combat-result.json", combat / "combat-saves.db", combat / "combat-migration.db"]
        # LOTE-047-B: habilidades no Core (protocolo 0.7.0): efeitos, custos, recargas, saves no meio da conjuração, migração, carga.
        abilities = temp / "abilities"
        step("abilities-end-to-end", [python, "-I", "-B", "tools/test_abilities.py", dotnet, abilities])
        results += [abilities / "abilities-result.json", abilities / "abilities-saves.db", abilities / "abilities-migration.db"]
        # LOTE-048-A: itens por instância no Core (protocolo 0.8.0): inventário, equipamentos, consumíveis, saves, migração, carga.
        items = temp / "items"
        step("items-end-to-end", [python, "-I", "-B", "tools/test_items.py", dotnet, items])
        results += [items / "items-result.json", items / "items-saves.db", items / "items-migration.db"]
        # LOTE-048-B: recompensas no Core (protocolo 0.9.0): drops, Ouro, coleta, expiração, saves, migração, carga.
        loot = temp / "loot"
        step("loot-end-to-end", [python, "-I", "-B", "tools/test_loot.py", dotnet, loot])
        results += [loot / "loot-result.json", loot / "loot-saves.db", loot / "loot-migration.db"]
        # LOTE-048-B-R1: ida até um drop e drops sem prazo (protocolo 0.10.0): cancelamento, saves, migração e chão no teto.
        drops = temp / "drops"
        step("drops-end-to-end", [python, "-I", "-B", "tools/test_drops.py", dotnet, drops])
        results += [drops / "drops-result.json", drops / "drops-saves.db", drops / "drops-migration.db"]
        # LOTE-048-B-R2: chão persistente (protocolo 0.11.0): ressurgimento em espera, migração, proximidade e 10.000 drops.
        world = temp / "world"
        step("world-end-to-end", [python, "-I", "-B", "tools/test_world.py", dotnet, world])
        results += [world / "world-result.json", world / "world-saves.db", world / "world-migration.db"]
        # LOTE-049-A: NPCs, diálogos e missões (protocolo 0.12.0): jornada, recusas, saves e migração do mundo persistente.
        quests = temp / "quests"
        step("quests-end-to-end", [python, "-I", "-B", "tools/test_quests.py", dotnet, quests])
        results += [quests / "quests-result.json", quests / "quests-saves.db", quests / "quests-migration.db"]
        # LOTE-050-A: regeneração, derrota e volta ao ponto seguro (protocolo 0.13.0): jornada, saves caído e migração das missões.
        vitality = temp / "vitality"
        step("vitality-end-to-end", [python, "-I", "-B", "tools/test_vitality.py", dotnet, vitality])
        results += [vitality / "vitality-result.json", vitality / "vitality-saves.db", vitality / "vitality-migration.db"]
        engine = os.environ.get("REA_GODOT")
        if engine:
            # LOTE-041-R4: "robustness" salva/carrega pela interface (P05) e simula falhas do host (P04).
            robustness = ["--suite", "robustness", "--saves", client / "gui-saves.db", "--expected", client / "gui-recover-expected.json"]
            for name, extra in (("first", []), ("second", ["--appearance", client / "other-appearance.json"]), ("robustness", robustness),
                                ("movement", ["--suite", "movement"])):  # LOTE-044: movimento contínuo e câmera
                step(f"godot-{name}", [engine, "--headless", "--path", GAME / "client", "res://main.tscn", "--", "--dotnet", dotnet,
                                       "--report", client / f"godot-{name}.json", *extra])
            step("client-godot-check", [python, "-I", "-B", "tools/test_client.py", dotnet, client, "--godot"])
            persistence = ["--suite", "persistence", "--saves", field / "field-gui.db", "--expected", field / "field-gui-expected.json"]
            for name, extra in (("first", []), ("second", ["--appearance", client / "other-appearance.json"]),
                                ("spatial", ["--suite", "spatial"]), ("persistence", persistence)):
                step(f"godot-field-{name}", [engine, "--headless", "--path", GAME / "client", "res://field.tscn", "--", "--dotnet", dotnet,
                                             "--report", field / f"godot-field-{name}.json", *extra])
            step("spatial-godot-check", [python, "-I", "-B", "tools/test_spatial.py", dotnet, field, "--godot"])
            # LOTE-045-B: o cliente do terreno (cena principal): previsão, câmera, salto, saves e migração.
            gui = ["--suite", "terrain-persistence", "--saves", terrain / "terrain-gui.db", "--expected", terrain / "terrain-gui-expected.json"]
            for name, extra in (("terrain", ["--suite", "terrain", "--scenario", terrain / "terrain-static-scenario.json", "--static", "1"]),
                                ("terrain-persistence", gui)):
                step(f"godot-{name}", [engine, "--headless", "--path", GAME / "client", "--", "--dotnet", dotnet,
                                       "--report", terrain / f"godot-{name}.json", *extra])
            step("terrain-godot-check", [python, "-I", "-B", "tools/test_terrain.py", dotnet, terrain, "--godot"])
            # LOTE-045-C: o cliente da região (res://region.tscn): desenho = terreno do Core = colisão da câmera, orçamento,
            # percurso, câmera, salto, 10.000 ticks contra o Core; saves pela interface no slot da região.
            # O cenário 0.4.0 é pedido explicitamente: o padrão da cena passou a ser o de comportamento (LOTE-046-C).
            region_gui = ["--suite", "region-persistence", "--saves", region / "region-gui.db",
                          "--scenario", GAME / "client" / "region-scenario.json"]
            for name, extra in (("region", ["--suite", "region", "--scenario", region / "region-static-scenario.json", "--static", "1"]),
                                ("humanoid", ["--suite", "humanoid", "--scenario", region / "region-static-scenario.json", "--static", "1", "--random-ticks", "3000"]),
                                ("creatures", ["--suite", "creatures", "--scenario", region / "region-fight-scenario.json", "--static", "1", "--fight", "1",
                                               "--random-ticks", "3000", "--saves", region / "region-creatures.db"]),
                                ("region-persistence", region_gui)):   # humanoid: LOTE-046-A; creatures: as criaturas animadas do LOTE-046-B
                step(f"godot-{name}", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                       "--report", region / f"godot-{name}.json", *extra])
            step("region-godot-check", [python, "-I", "-B", "tools/test_region.py", dotnet, region, "--godot"])
            step("godot-behaviour", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                     "--report", behaviour / "godot-behaviour.json", "--suite", "behaviour",
                                     "--scenario", GAME / "client" / "region-behavior-scenario.json",
                                     "--saves", behaviour / "behaviour-gui.db"])
            results.append(behaviour / "behaviour-gui.db")
            step("godot-combat", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                  "--report", combat / "godot-combat.json", "--suite", "combat",
                                  "--scenario", GAME / "client" / "region-combat-scenario.json", "--saves", combat / "combat-gui.db"])
            results.append(combat / "combat-gui.db")
            step("godot-abilities", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                     "--report", abilities / "godot-abilities.json", "--suite", "abilities",
                                     "--scenario", GAME / "client" / "region-abilities-scenario.json", "--saves", abilities / "abilities-gui.db"])
            results.append(abilities / "abilities-gui.db")
            step("godot-items", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                 "--report", items / "godot-items.json", "--suite", "items",
                                 "--scenario", GAME / "client" / "region-items-scenario.json", "--saves", items / "items-gui.db"])
            results.append(items / "items-gui.db")
            # LOTE-048-C: equipamentos visíveis, origem do tiro e painel do alvo (só apresentação; save próprio).
            step("godot-gear", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                "--report", items / "godot-gear.json", "--suite", "gear",
                                "--scenario", GAME / "client" / "region-items-scenario.json", "--saves", items / "gear-gui.db"])
            results.append(items / "gear-gui.db")
            # O padrão da cena é o cenário 0.12.0 (LOTE-049-A); por isso os de cima e o "world" são pedidos explicitamente.
            step("godot-loot", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                "--report", loot / "godot-loot.json", "--suite", "loot",
                                "--scenario", GAME / "client" / "region-loot-scenario.json", "--saves", loot / "loot-gui.db"])
            results.append(loot / "loot-gui.db")
            step("godot-drops", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                 "--report", drops / "godot-drops.json", "--suite", "drops",
                                 "--scenario", GAME / "client" / "region-drops-scenario.json", "--saves", drops / "drops-gui.db"])
            step("godot-drops-crowd", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                       "--report", drops / "godot-drops-crowd.json", "--suite", "drops-crowd",
                                       "--scenario", drops / "drops-crowd-scenario.json", "--saves", drops / "drops-crowd-gui.db"])
            results.append(drops / "drops-gui.db")
            step("godot-world", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                 "--report", world / "godot-world.json", "--suite", "world",
                                 "--scenario", GAME / "client" / "region-world-scenario.json",
                                 "--slot", "full", "--saves", world / "world-gui.db"])
            results.append(world / "world-gui.db")
            # LOTE-049-A: NPCs, conversa e diário; desde o LOTE-050-A o cenário 0.12.0 é pedido explicitamente.
            step("godot-quests", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                  "--report", quests / "godot-quests.json", "--suite", "quests",
                                  "--scenario", GAME / "client" / "region-quests-scenario.json", "--saves", quests / "quests-gui.db"])
            results.append(quests / "quests-gui.db")
            # LOTE-050-A: o padrão da cena passou a ser o cenário 0.13.0 (derrota, contagem e volta ao acampamento).
            step("godot-vitality", [engine, "--headless", "--path", GAME / "client", "res://region.tscn", "--", "--dotnet", dotnet,
                                    "--report", vitality / "godot-vitality.json", "--suite", "vitality", "--saves", vitality / "vitality-gui.db"])
            results.append(vitality / "vitality-gui.db")
        else:
            print("SKIP godot: REA_GODOT is not set; the graphical client was not exercised")
        step("independent-validation", [python, "-I", "-B", "tools/validate_contracts.py", *results])
        # B4: determinismo entre processos, execução incremental, morte do processo, replay no Headless.
        lab = temp / "simlab"
        step("simlab-end-to-end", [python, "-I", "-B", "tools/test_simlab.py", dotnet, lab])
        step("independent-simlab-validation", [python, "-I", "-B", "tools/validate_simlab.py", "simlab/duel-basic.json",
                                               lab / "report.json", "--replay", "0", "3", lab / "replay-0-3.json",
                                               "--replay", "0", "3", lab / "headless-0-3.json"])

        if "--reproducible" in sys.argv:
            copy = temp / "other-path" / "game"
            shutil.copytree(GAME, copy, ignore=shutil.ignore_patterns("bin", "obj", ".venv", "artifacts", "__pycache__"))
            step("clean-restore", [dotnet, "restore", "Rea.slnx", "--locked-mode", "--disable-parallel", *RESTORE_FLAGS], cwd=copy)
            step("clean-build", [dotnet, "build", "Rea.slnx", "--no-restore", *BUILD_FLAGS], cwd=copy, show=False)
            first, second = digests(GAME), digests(copy)
            print("assemblies:", json.dumps(first, indent=1))
            if first != second:
                raise SystemExit(f"CI failed: build is not reproducible: {second}")
            print("reproducible: identical assemblies from two different directories")

    print(json.dumps({"sdk": version, "result": "PASS", "steps": steps}))


if __name__ == "__main__":
    try:
        main()
    except contained.Blocked as blocked:
        print(contained.describe(blocked))
        sys.exit(75)
