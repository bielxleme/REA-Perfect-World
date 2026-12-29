"""Fabricação com um NPC artesão, de ponta a ponta, com processos reais (LOTE060-A).

Uso: python -I -B tools/test_crafting.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> crafting-result.json, crafting-saves.db e crafting-migration.db para o validador independente. O pátio é o da
viagem longa com a artesã (fixture crafting-fight) e o Vale é o cenário region-crafting-scenario.json; não há interface de oficina
(LOTE060-B). Só dados sintéticos e tempo simulado.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import test_travel as travel  # noqa: E402
import test_long_travel as far  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

VALIDATOR = contracts.validator("client-response-0.18.schema.json", ("scenario-0.18.schema.json",))
RESULT, act, point = behaviour.RESULT, behaviour.act, travel.point
FIXTURES = base.GAME / "fixtures" / "valid"
CLIENT = base.GAME / "client"


def written(out, name, document):
    path = out / f"{name}.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def yards(out):
    """O pátio da viagem longa (0.17.0) e o mesmo com a artesã e as receitas (0.18.0), sem roteiro."""
    old = json.loads((FIXTURES / "long-travel.json").read_text(encoding="utf-8"))
    source = json.loads((FIXTURES / "crafting-fight.json").read_text(encoding="utf-8"))
    old.update(commands=[], ticks=0)
    old["entities"] = [e for e in old["entities"] if e["id"] != "friend"]  # o estado do protocolo é o do primeiro personagem
    new = json.loads(json.dumps(old))
    new["version"] = "0.18.0"
    for name in ("npcs", "dialogues"):
        new["lore"][name] += source["lore"][name][len(new["lore"][name]):]
    new["crafting"] = source["crafting"]
    return written(out, "crafting-yard-previous", old), written(out, "crafting-yard", new)


def count(state, item, name="hero"):
    """O que o personagem tem guardado (o que está no corpo não conta)."""
    hero = next(e for e in state["entities"] if e["id"] == name)
    return sum(i["quantity"] for i in hero["inventory"]["items"] if i["item"] == item and i["slot"] is None)


def view(state, recipe):
    """(refusal, [(item, held, reserved)]) da receita no estado."""
    entry = next(r for r in state["crafting"]["recipes"] if r["id"] == recipe)
    return entry["refusal"], [(i["item"], i["held"], i["reserved"]) for i in entry["inputs"]]


class Bench(travel.Session):
    def bag(self):
        return (self.hero()["inventory"], self.hero()["gold"], self.state["crafting"]["next"])

    def craft(self, recipe, request):
        mark = len(self.events)
        self.do("craft", recipe=recipe, request=request)
        made = [e for e in self.events[mark:] if e["type"] == "itemcrafted"]
        check(len(made) == 1 and made[0]["recipe"] == recipe, f"{recipe}: {self.events[mark:]}")
        return made[0]

    def refused(self, code, recipe, request):
        """Recusado: o inventário (com os UIDs), o Ouro e a contagem ficam como estavam."""
        before = self.bag()
        reply = self.step(act(0, "craft", recipe=recipe, request=request), ticks=1)
        check([r["code"] for r in reply["rejected"]] == [code], f"{recipe} {request}: {reply['rejected']}")
        check(self.bag() == before and not [e for e in reply["events"] if e["type"] == "itemcrafted"], f"{code} changed something")


def crafting(dotnet, scenario):
    """Fabricar, repetir o pedido, faltar material e gastar o excedente sem tocar no que a missão pede."""
    session = Bench(dotnet, scenario)
    check(session.state["crafting"]["next"] == 1, "a craft before any order")
    check(view(session.state, "brew-tonic") == ("", [("slime-gel", 5, 0)]), f"{view(session.state, 'brew-tonic')}")
    session.refused("NO_CONVERSATION", "brew-tonic", 1)
    session.do("talk", npc="artisan")
    session.refused("UNKNOWN_RECIPE", "nothing", 1)
    session.refused("STALE_REQUEST", "brew-tonic", 2)

    tonics, gold = count(session.state, "tonic"), session.hero()["gold"]
    made = session.craft("brew-tonic", 1)
    check((made["npc"], made["item"], made["quantity"], made["taken"]) == ("artisan", "tonic", 1, [{"item": "slime-gel", "quantity": 3}]), f"{made}")
    check((count(session.state, "tonic"), count(session.state, "slime-gel"), session.hero()["gold"]) == (tonics + 1, 2, gold), "wrong balance")
    session.refused("STALE_REQUEST", "brew-tonic", 1)  # o mesmo pedido outra vez não fabrica de novo
    session.refused("NOT_ENOUGH_ITEMS", "brew-tonic", 2)
    check(view(session.state, "brew-tonic")[0] == "NOT_ENOUGH_ITEMS", "the view still offers it")

    uids = {i["uid"] for i in session.hero()["inventory"]["items"]}
    session.craft("synthetic-vest", 2)
    pieces = session.hero()["inventory"]["items"]
    fresh = [i for i in pieces if i["uid"] not in uids]
    check(len(fresh) == 1 and fresh[0]["item"] == "padded-vest" and len({i["uid"] for i in pieces}) == len(pieces), f"identities: {fresh}")
    check(session.state["crafting"]["next"] == 3, "the count did not advance")
    session.close()

    held = Bench(dotnet, scenario)
    for kind, fields in (("talk", {"npc": "warden"}), ("choose", {"option": "take-cleanup"}), ("leave", {}), ("talk", {"npc": "artisan"})):
        held.do(kind, **fields)
    check(view(held.state, "brew-tonic") == ("", [("slime-gel", 5, 2)]), f"{view(held.state, 'brew-tonic')}")
    held.craft("synthetic-vest", 1)  # o excedente: 5 guardados, 2 reservados
    check(view(held.state, "brew-tonic") == ("QUEST_ITEM", [("slime-gel", 3, 2)]), f"{view(held.state, 'brew-tonic')}")
    held.refused("QUEST_ITEM", "brew-tonic", 2)
    held.close()
    print("crafting: manual, instant, sequential; refusals changed nothing; the quest materials stayed")
    return session


def determinism(dotnet, out, scenario, session):
    results, outcome = [], None
    for size in (1, 1, 2):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], scenario)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "crafting-run", scenario)
    (out / "crafting-result.json").write_bytes(document)
    played = json.loads((out / "crafting-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")
    print("crafting determinism: host, batches and headless agree; the independent replay agrees")


def saves(dotnet, out, scenario):
    """A contagem e as identidades voltam com o save; o pedido já atendido continua atendido."""
    for stale in out.glob("crafting-saves.db*"):
        stale.unlink()
    db = out / "crafting-saves.db"
    ask = {"op": "advance", "from": 0, "ticks": 8, "commands": [
        act(0, "talk", npc="artisan"), act(1, "craft", recipe="brew-tonic", request=1)]}
    saved = decoded(behaviour.run_host(dotnet, [ask, {"op": "save", "slot": "bench"}, STATE], scenario, db))
    before = saved[-1]["state"]
    check(not saved[0]["rejected"] and saved[1]["save"]["slot"] == "bench", f"{saved[0]['rejected']} {saved[1]}")

    again = {"op": "advance", "from": 8, "ticks": 1, "commands": [act(0, "craft", recipe="brew-tonic", request=1)]}
    loaded = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "bench"}, again], scenario, db))
    check(loaded[0]["state"]["entities"][0]["inventory"] == before["entities"][0]["inventory"], "the inventory changed in the save")
    check(loaded[0]["state"]["crafting"]["next"] == 2, "the count was lost")
    check([r["code"] for r in loaded[1]["rejected"]] == ["STALE_REQUEST"], f"crafted twice after a load: {loaded[1]['rejected']}")
    print("crafting saves: identities and the count survived; the old request stayed refused")


def migration(dotnet, out, old, scenario):
    """O save 0.16.0 só entra por pedido explícito, com backup, noutro slot; o original e o cenário antigo ficam intactos."""
    for stale in out.glob("crafting-migration.db*"):
        stale.unlink()
    db = out / "crafting-migration.db"
    world.use(old, far.VALIDATOR)
    walk = [{"op": "advance", "from": 0, "ticks": 8, "commands": [act(0, "move-to", **point((1.5, 6.0)))]}, *far.wait(8, 16)]
    saved = decoded(behaviour.run_host(dotnet, [*walk, {"op": "save", "slot": "walking"}, STATE], old, db))[-1]["state"]
    check(far.hero_of({"state": saved})["fighter"]["travel"], "the 0.17.0 save is not on the way")

    world.use(scenario, VALIDATOR)
    before = rows(db)
    refused = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "walking"}], scenario, db))[0]
    check(refused["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"{refused}")
    order = {"op": "migrate", "from": "walking", "slot": "crafted"}
    moved = decoded(behaviour.run_host(dotnet, [order, order], scenario, db))
    check(moved[0].get("save") == {"slot": "crafted", "revision": 1, "migratedFrom": "walking"}, f"{moved[0].get('error')}")
    check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
    now = moved[0]["state"]
    for a, b in zip(saved["entities"], now["entities"]):
        keys = ("x", "y", "gold", "experience", "health", "energy", "abilities", "inventory")
        check(all(a[k] == b[k] for k in keys), f"{a['id']} changed: {[k for k in keys if a[k] != b[k]]}")
    check(saved["lore"]["quests"] == now["lore"]["quests"] and now["crafting"]["next"] == 1, "the journal changed")
    check(far.hero_of(moved[0])["fighter"]["travel"]["held"], "the migrated travel is not held")
    check([r for r in rows(db) if r[0] == "walking"] == before, "the original changed")
    check(len(list(out.glob("crafting-migration.db.pre-crafting*.bak"))) == 1, "backup")

    world.use(old, far.VALIDATOR)
    original = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": "walking"}, STATE], old, db))[1]["state"]
    check(original["tick"] == saved["tick"], "the original no longer loads in its own scenario")
    print("crafting migration: the 0.17.0 save moved with backup into another slot; the original stayed")


def valley(dotnet, out):
    """O Vale: o cenário do cliente é o da navegação longa com o artesão; nele se fabrica o tônico e o save do Vale migra."""
    previous, scenario = CLIENT / "region-long-travel-scenario.json", CLIENT / "region-crafting-scenario.json"
    old, new = (json.loads(path.read_text(encoding="utf-8")) for path in (previous, scenario))
    stripped = json.loads(json.dumps(new))
    stripped.pop("crafting")
    stripped["version"] = "0.17.0"
    for name in ("npcs", "dialogues"):
        stripped["lore"][name] = stripped["lore"][name][:len(old["lore"][name])]
    check(stripped == old, "the client crafting scenario changes more than the workshop")
    check([r["id"] for r in new["crafting"]["recipes"]] == ["brew-tonic"], "the synthetic recipe leaked into the Vale")

    db = out / "crafting-migration.db"
    world.use(previous, far.VALIDATOR)
    decoded(behaviour.run_host(dotnet, [{"op": "advance", "from": 0, "ticks": 8, "commands": []}, {"op": "save", "slot": "valley"}], previous, db))
    world.use(scenario, VALIDATOR)
    moved = decoded(behaviour.run_host(dotnet, [{"op": "migrate", "from": "valley", "slot": "valley-crafting"}], scenario, db))[0]
    check(moved.get("save", {}).get("migratedFrom") == "valley", f"{moved.get('error')}")

    stocked = json.loads(json.dumps(new))  # só para o teste: o herói já traz o gel que os slimes deixariam
    next(e for e in stocked["entities"] if e["id"] == "hero")["inventory"]["items"].append({"item": "slime-gel", "quantity": 3})
    path = written(out, "crafting-valley-stocked", stocked)
    world.use(path, VALIDATOR)
    session = Bench(dotnet, path)
    session.go_to((14.2, 45.6))
    session.arrive((14.2, 45.6))
    session.do("talk", npc="caio")
    tonics = count(session.state, "tonic")
    session.craft("brew-tonic", 1)
    check((count(session.state, "tonic"), count(session.state, "slime-gel")) == (tonics + 1, 0), "wrong balance in the Vale")
    session.close()
    print("crafting valley: the artisan is reachable, the tonic was brewed and the valley save migrated")


def main():
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    old, scenario = yards(out)
    world.use(scenario, VALIDATOR)
    session = crafting(dotnet, scenario)
    determinism(dotnet, out, scenario, session)
    saves(dotnet, out, scenario)
    migration(dotnet, out, old, scenario)
    valley(dotnet, out)
    print("crafting: all checks passed")


if __name__ == "__main__":
    main()
