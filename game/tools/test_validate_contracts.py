"""Testes da leitura numérica exata do validador independente (LOTE-038).

Uso: python -I -B game/tools/test_validate_contracts.py (com REA_PYDEPS apontando as dependências).
"""
import contextlib
import hashlib
import io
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


class AbilityReplayTests(unittest.TestCase):
    """LOTE-047-B: o replay independente do 0.7.0 acusa qualquer custo, dano, prazo ou evento que não devia estar lá."""

    def problems(self, edit=lambda d: None):
        path = v.ROOT / "fixtures" / "valid" / "abilities-fight.result.json"
        document = v.load(path)
        edit(document)
        return v.check_field(v.load(path.with_name("abilities-fight.json")), document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def event(kind, **fields):
            def edit(document):
                next(e for e in document["events"] if e["type"] == kind).update(fields)
            return edit

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        for name, edit in {
            "health": lambda d: hero(d).update(health=1),
            "energy": lambda d: hero(d).update(energy=hero(d)["energy"] + 1),
            "cooldown": lambda d: hero(d)["fighter"]["cooldowns"][0].update(until=d["tick"] + 1),
            "effect": lambda d: hero(d)["effects"].pop(),
            "learned": lambda d: hero(d)["abilities"].pop(),
            "cost": event("spent", cost=9),
            "damage": event("damaged", amount=1),
            "stacks": event("affected", stacks=2),
            "twice": lambda d: d["events"].insert(0, dict(d["events"][0])),
            "missing": lambda d: d["events"].remove(next(e for e in d["events"] if e["type"] == "faded")),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])

    def test_hybrid_shock_wave_approach_margin_and_local_cast(self):
        scenario = v.load(v.ROOT / "client" / "region-vitality-scenario.json")
        shock = next(a for a in scenario["abilities"]["entries"] if a["id"] == "shock-wave")
        self.assertTrue(shock["approachSelectedTarget"])
        self.assertEqual(shock["approachMargin"], 1_000_000)

        # 1. Sem alvo selecionado: conjura no local imediatamente.
        local = dict(scenario, ticks=25, commands=[{"tick": 0, "type": "ability", "entity": "hero", "ability": "shock-wave"}])
        bodies = v.start_bodies(local)
        start_xy = (bodies["hero"]["x"], bodies["hero"]["y"])
        auto = v.autonomy_of(local, bodies, local["seed"])
        problems, _ = v.replay_motion(local, bodies, 0, local["seed"], local["commands"], local["ticks"], [], auto=auto)
        self.assertEqual(problems, [])
        self.assertEqual((bodies["hero"]["x"], bodies["hero"]["y"]), start_xy)
        self.assertTrue(any(e.get("ability") == "shock-wave" and e.get("stage") == "impact" and e.get("target") == "hero" for e in auto.events))

        # 2. Com inimigo distante selecionado: aproxima respeitando a margem experimental de 1 m antes do windup e atinge o alvo.
        guided = dict(scenario, ticks=260, commands=[
            {"tick": 0, "type": "target", "entity": "hero", "target": "slime-a"},
            {"tick": 1, "type": "ability", "entity": "hero", "ability": "shock-wave"},
        ])
        gbodies = v.start_bodies(guided)
        gauto = v.autonomy_of(guided, gbodies, guided["seed"])
        gproblems, _ = v.replay_motion(guided, gbodies, 0, guided["seed"], guided["commands"], guided["ticks"], [], auto=gauto)
        self.assertEqual(gproblems, [])
        self.assertNotEqual((gbodies["hero"]["x"], gbodies["hero"]["y"]), start_xy)
        self.assertTrue(any(e.get("ability") == "shock-wave" and e.get("stage") == "impact" and e.get("target") == "slime-a" for e in gauto.events))
        self.assertTrue(any(e.get("type") == "damaged" and e.get("skill") == "shock-wave" and e.get("target") == "slime-a" for e in gauto.events))


class ItemReplayTests(unittest.TestCase):
    """LOTE-048-A: o replay independente do 0.8.0 acusa item, quantidade, lugar, bônus ou evento que não devia estar lá."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "items-fight.result.json"
        scenario, document = v.load(path.with_name("items-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def stock(document):
            return next(e for e in document["entities"] if e["id"] == "hero")["inventory"]

        def event(kind, **fields):
            return lambda s, d: next(e for e in d["events"] if e["type"] == kind).update(fields)

        def command(kind, **fields):
            return lambda s, d: next(c for c in s["commands"] if c["type"] == kind).update(fields)

        for name, edit in {
            "quantity": lambda s, d: stock(d)["items"][0].update(quantity=stock(d)["items"][0]["quantity"] + 1),
            "lost": lambda s, d: stock(d)["items"].pop(0),
            "copied": lambda s, d: stock(d)["items"].append(dict(stock(d)["items"][0])),
            "identity": lambda s, d: stock(d)["items"][0].update(uid="hero:99"),
            "place": lambda s, d: stock(d)["items"][0].update(space=19),
            "minted": lambda s, d: stock(d).update(minted=stock(d)["minted"] + 1),
            "ready": lambda s, d: stock(d).update(readyAt=stock(d)["readyAt"] + 1),
            "used": event("item-used", quantity=99),
            "healed by": event("item-used", health=1),
            "equipped": event("item-equipped", slot="armor"),
            "missing": lambda s, d: d["events"].remove(next(e for e in d["events"] if e["type"] == "item-used")),
            # Comandos que o Core não aceitaria: o replay os refaz e discorda do resultado.
            "too many": command("split-item", quantity=9999),
            "no such item": command("use", uid="hero:99"),
            "bonus": lambda s, d: next(i for i in s["items"]["entries"] if i["category"] == "weapon")["bonus"].update(attack=90),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class LootReplayTests(unittest.TestCase):
    """LOTE-048-B: o replay independente do 0.9.0 acusa recompensa inventada, duplicada ou alterada."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "loot-fight.result.json"
        scenario, document = v.load(path.with_name("loot-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def event(kind, **fields):
            return lambda s, d: next(e for e in d["events"] if e["type"] == kind).update(fields)

        def command(kind, **fields):
            return lambda s, d: next(c for c in s["commands"] if c["type"] == kind).update(fields)

        def table(**fields):
            return lambda s, d: s["loot"]["tables"][0]["items"][0].update(fields)

        for name, edit in {
            "gold": lambda s, d: hero(d).update(gold="1"),
            "auto": lambda s, d: hero(d).update(autoCollect=not hero(d)["autoCollect"]),
            "ground": lambda s, d: d["drops"].append({"id": "drop:99", "source": "slime-a", "item": None, "quantity": 1, "x": 1500000,
                                                      "y": 1500000, "z": 0, "until": 9999}),
            "count": lambda s, d: d.update(dropped=d["dropped"] + 1),
            "more gold": event("dropped", quantity=1000),
            "place": event("dropped", x=1500000),
            "deadline": event("dropped", until=9999),
            "balance": event("collected", gold="999"),
            "collected twice": lambda s, d: d["events"].insert(0, dict(next(e for e in d["events"] if e["type"] == "collected"))),
            "not expired": lambda s, d: d["events"].remove(next(e for e in d["events"] if e["type"] == "expired")),
            "lifetime": lambda s, d: s["loot"].update(lifetime=s["loot"]["lifetime"] + 1),
            "range": lambda s, d: s["loot"].update(range=1),
            "quantity table": table(min=2, max=2),
            # Comandos que o Core não aceitaria: o replay os refaz e discorda do resultado.
            "no such drop": command("collect", drop="drop:99"),
            "same drop twice": command("collect", drop="drop:1"),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class DropsReplayTests(unittest.TestCase):
    """LOTE-048-B-R1: o replay independente do 0.10.0 acusa prazo inventado, ida até o item falsificada ou pilha alterada."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "drops-fight.result.json"
        scenario, document = v.load(path.with_name("drops-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        def unfetch(s, d):
            s["commands"] = [c for c in s["commands"] if c["type"] != "fetch"]

        for name, edit in {
            "deadline on a permanent drop": lambda s, d: next(e for e in d["events"] if e["type"] == "dropped" and e["until"] == 0).update(until=9999),
            "no release": lambda s, d: d["events"].remove(first(d, "released")),
            "release reason": lambda s, d: first(d, "released").update(reason="gone"),
            "stack quantity": lambda s, d: first(d, "dropped").update(quantity=first(d, "dropped")["quantity"] + 1),
            "lifetime": lambda s, d: s["loot"].update(lifetime=600),
            "creature lifetime": lambda s, d: s["loot"]["tables"][1].update(lifetime=241),
            "never fetched": unfetch,
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class WorldReplayTests(unittest.TestCase):
    """LOTE-048-B-R2: o replay independente do 0.11.0 acusa ressurgimento sem espaço, capacidade trocada ou recompensa sumida."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "world-fight.result.json"
        scenario, document = v.load(path.with_name("world-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        for name, edit in {
            "room that was not there": lambda s, d: s["loot"].update(capacity=1000),  # o ressurgimento não teria esperado
            "a reward that vanished": lambda s, d: d["events"].remove(first(d, "dropped")),
            "a respawn out of time": lambda s, d: first(d, "respawned").update(tick=str(int(first(d, "respawned")["tick"]) - 1)),
            "a lifetime on the ground": lambda s, d: first(d, "dropped").update(until=1),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class QuestReplayTests(unittest.TestCase):
    """LOTE-049-A: o replay independente do 0.12.0 acusa recompensa inventada, entrega repetida, progresso falso ou NPC trocado."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "quests-fight.result.json"
        scenario, document = v.load(path.with_name("quests-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def again(scenario):
            scenario["commands"].append({"tick": 305, "type": "choose", "entity": "hero", "option": "give-cleanup"})
            scenario["commands"].sort(key=lambda c: c["tick"])

        for name, edit in {
            "a bigger reward": lambda s, d: s["lore"]["quests"][0]["reward"].update(gold=8),
            "a reward that vanished": lambda s, d: d["events"].remove(first(d, "quest-rewarded")),
            "a second delivery": lambda s, d: again(s),
            "progress without a defeat": lambda s, d: hero(d)["journal"]["quests"][1].update(progress=[0]),
            "a journal that forgets": lambda s, d: hero(d)["journal"]["quests"].pop(0),
            "an npc moved out of reach": lambda s, d: s["lore"]["npcs"][0].update(x=6_000_000),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class VitalityReplayTests(unittest.TestCase):
    """LOTE-050-A: o replay independente do 0.13.0 acusa volta grátis, energia ou recarga recuperadas na queda, ponto trancado,
    regeneração que muda em combate e modificador ignorado."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "vitality-fight.result.json"
        scenario, document = v.load(path.with_name("vitality-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        for name, edit in {
            "a return with full life": lambda s, d: first(d, "revived").update(health=1250),
            "a return before the delay": lambda s, d: first(d, "revived").update(tick=93),
            "energy refilled by the defeat": lambda s, d: hero(d).update(energy=hero(d)["maxEnergy"] - 1),
            "a cooldown cleared by the defeat": lambda s, d: hero(d)["fighter"].update(cooldowns=hero(d)["fighter"]["cooldowns"][1:]),
            "a locked haven used": lambda s, d: s["vitality"]["havens"][1].update(unlocked=True),
            "a faster regeneration": lambda s, d: s["vitality"]["regeneration"].update(life=5),
            "a modifier ignored": lambda s, d: s["abilities"]["entries"][-1]["effects"][0].update(power=200),
            "a haven forgotten": lambda s, d: hero(d)["vitals"].update(havens=[]),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class TrainerReplayTests(unittest.TestCase):
    """LOTE052: o replay independente do 0.14.0 acusa lição de graça, mais barata, sem requisito, de outro instrutor, longe ou repetida."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "trainer-fight.result.json"
        scenario, document = v.load(path.with_name("trainer-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def order(scenario, **command):
            scenario["commands"].append({"entity": "hero", **command})
            scenario["commands"].sort(key=lambda c: c["tick"])

        for name, edit in {
            "a cheaper lesson": lambda s, d: s["trainer"]["offers"][0].update(gold=3),
            "a lesson above the balance": lambda s, d: s["trainer"]["offers"][1].update(gold=4),
            "a requirement not met": lambda s, d: s["trainer"]["offers"][1]["when"][0].update(min=3),
            "an item not charged": lambda s, d: first(d, "ability-learned").update(taken=[]),
            "a lesson that vanished": lambda s, d: d["events"].remove(first(d, "ability-learned")),
            "gold given back": lambda s, d: hero(d).update(gold="4"),
            "an ability from nowhere": lambda s, d: hero(d)["abilities"].append("rime"),
            "a forgotten ability": lambda s, d: hero(d)["abilities"].pop(),
            "the same lesson twice": lambda s, d: order(s, tick=183, type="learn", offer="teach-wound"),
            "a lesson without the talk": lambda s, d: order(s, tick=186, type="learn", offer="teach-recovery"),
            "a lesson by another npc": lambda s, d: s["trainer"]["offers"][1].update(npc="warden"),
            "an instructor out of reach": lambda s, d: s["lore"]["npcs"][2].update(x=7_000_000, y=7_000_000),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class MerchantReplayTests(unittest.TestCase):
    """LOTE053: o replay independente do 0.15.0 acusa preço, quantidade, saldo ou item que não batem, pedido repetido e venda proibida."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "merchant-fight.result.json"
        scenario, document = v.load(path.with_name("merchant-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind):
            return next(e for e in document["events"] if e["type"] == kind)

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def deal(scenario, request):
            return next(c for c in scenario["commands"] if c.get("request") == request)

        def order(scenario, **command):
            scenario["commands"].append({"entity": "hero", **command})
            scenario["commands"].sort(key=lambda c: c["tick"])

        for name, edit in {
            "a cheaper purchase": lambda s, d: s["merchant"]["offers"][0].update(buy=4),
            "a purchase above the balance": lambda s, d: s["merchant"]["offers"][1].update(buy=4),
            "a better paid sale": lambda s, d: s["merchant"]["offers"][4].update(sell=7),
            "a total that does not add up": lambda s, d: first(d, "item-bought").update(total=4),
            "a purchase that vanished": lambda s, d: d["events"].remove(first(d, "item-bought")),
            "gold given back": lambda s, d: hero(d).update(gold="5"),
            "goods never sold": lambda s, d: next(i for i in hero(d)["inventory"]["items"] if i["uid"] == "hero:6").update(quantity=4),
            "a deal not counted": lambda s, d: hero(d)["journal"].update(trades=4),
            "the same request twice": lambda s, d: deal(s, 5).update(request=4),
            "a request ahead of its time": lambda s, d: deal(s, 5).update(request=6),
            "more than the pile": lambda s, d: deal(s, 1).update(quantity=5),
            "a locked item sold": lambda s, d: s["merchant"]["locked"].append({"item": "padded-vest", "reason": "bound"}),
            "an equipped item sold": lambda s, d: deal(s, 1).update(uid="hero:1", quantity=1),
            "a sale after the talk": lambda s, d: order(s, tick=230, type="sell", uid="hero:5", quantity=1, request=6),
            "a deal by another npc": lambda s, d: s["merchant"]["offers"][0].update(npc="teacher"),
            "a merchant out of reach": lambda s, d: s["lore"]["npcs"][3].update(x=7_000_000, y=7_000_000),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])

    def test_goods_a_quest_still_needs_are_not_sold(self):
        problems = self.problems(lambda s, d: (
            s["commands"].__setitem__(slice(None), [{"tick": 0, "type": "talk", "entity": "hero", "npc": "warden"},
                                                    {"tick": 1, "type": "choose", "entity": "hero", "option": "take-cleanup"},
                                                    {"tick": 2, "type": "talk", "entity": "hero", "npc": "peddler"},
                                                    {"tick": 3, "type": "sell", "entity": "hero", "uid": "hero:9", "quantity": 4, "request": 1}])))
        self.assertTrue(any("accepted sell" in p for p in problems), problems)


class TravelReplayTests(unittest.TestCase):
    """LOTE055-A: o replay independente do 0.16.0 acusa destino, chegada, desistência ou caminho que não batem e pedido recusável."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "travel-fight.result.json"
        scenario, document = v.load(path.with_name("travel-fight.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def first(document, kind, **fields):
            return next(e for e in document["events"] if e["type"] == kind and all(e[k] == w for k, w in fields.items()))

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def command(scenario, tick):
            return next(c for c in scenario["commands"] if c["tick"] == tick and c["type"] == "move-to")

        for name, edit in {
            "another destination": lambda s, d: command(s, 230).update(x=2_000_000),
            "an arrival that vanished": lambda s, d: d["events"].remove(first(d, "travel-ended")),
            "an arrival reported as cancelled": lambda s, d: first(d, "travel-ended").update(reason="cancelled"),
            "a cancellation by steering that vanished": lambda s, d: d["events"].remove(first(d, "travel-ended", tick=307)),
            "a travel left behind": lambda s, d: hero(d)["fighter"].update(travel={
                "x": 1_500_000, "y": 6_000_000, "wayX": -1, "wayY": -1, "lastX": -1, "lastY": -1, "stalls": 0, "held": False}),
            "a different end position": lambda s, d: hero(d).update(y=hero(d)["y"] + 1),
            "a destination on a body": lambda s, d: command(s, 230).update(x=1_500_000, y=2_500_000),
            "a destination out of range": lambda s, d: s["travel"].update(range=1_000_000),
            "a resume of nothing": lambda s, d: command(s, 230).update(type="resume-travel"),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class LongTravelReplayTests(unittest.TestCase):
    """LOTE058-A: o replay independente do 0.17.0 aceita o destino além de 30 m e acusa o que não bate, inclusive o motivo do fim."""

    def problems(self, edit=lambda scenario, document: None):
        path = v.ROOT / "fixtures" / "valid" / "long-travel.result.json"
        scenario, document = v.load(path.with_name("long-travel.json")), v.load(path)
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def command(scenario):
            return next(c for c in scenario["commands"] if c["type"] == "move-to")

        for name, edit in {
            "another far destination": lambda s, d: command(s).update(x=44_000_000),
            "beyond the range": lambda s, d: s["travel"].update(range=30_000_000),
            "a budget too small to have started": lambda s, d: s["travel"].update(search=64),
            "a given up travel reported as exhausted": lambda s, d: next(
                e for e in d["events"] if e["type"] == "travel-ended").update(reason="exhausted"),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])


class CraftingReplayTests(unittest.TestCase):
    """LOTE060-A: o replay independente da fabricação aceita o golden e acusa o que não bate; a regra anti-arbitragem é refeita à parte."""

    def scenario(self, name="crafting-fight"):
        folder = "invalid" if name.startswith("v18-") else "valid"
        return v.load(v.ROOT / "fixtures" / folder / f"{name}.json")

    def problems(self, edit=lambda scenario, document: None):
        scenario, document = self.scenario(), v.load(v.ROOT / "fixtures" / "valid" / "crafting-fight.result.json")
        edit(scenario, document)
        return v.check_field(scenario, document)

    def test_the_golden_is_reproduced(self):
        self.assertEqual(self.problems(), [])

    def test_tampering_is_noticed(self):
        def crafted(document):
            return next(e for e in document["events"] if e["type"] == "item-crafted")

        def hero(document):
            return next(e for e in document["entities"] if e["id"] == "hero")

        def command(scenario, request):
            return next(c for c in scenario["commands"] if c.get("request") == request)

        def recipe(scenario, index=0):
            return scenario["crafting"]["recipes"][index]

        for name, edit in {
            "a craft that vanished": lambda s, d: d["events"].remove(crafted(d)),
            "another product": lambda s, d: crafted(d).update(item="tonic"),
            "a count left behind": lambda s, d: hero(d)["journal"].update(crafts=1),
            "a repeated request": lambda s, d: command(s, 2).update(request=1),
            "more materials than there are": lambda s, d: recipe(s).update(inputs=[{"item": "slime-gel", "quantity": 9}]),
            "another NPC's recipe": lambda s, d: recipe(s).update(npc="warden"),
            "a level not reached": lambda s, d: recipe(s).update(when=[{"kind": "level", "min": 2}]),
        }.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.problems(edit), [])

    def test_materials_a_quest_awaits_are_not_accepted(self):
        import validate_crafting
        self.assertEqual(validate_crafting.economy(self.scenario("v18-craft-what-a-quest-needs")), [])
        scenario = self.scenario("v18-craft-what-a-quest-needs")
        refused = scenario["commands"][-1]
        bodies = v.start_bodies(scenario)
        replay = v.autonomy_of(scenario, bodies, scenario["seed"])
        found = [problem for c in scenario["commands"] if c["type"] in ("talk", "choose", "leave", "craft") for problem in
                 replay.command(c["tick"], c)]
        self.assertEqual(found, [f"hero accepted craft at {refused['tick']}"])

    def test_no_recipe_makes_gold_out_of_gold(self):
        import validate_crafting
        self.assertEqual(validate_crafting.economy(self.scenario()), [])
        for name in ("v18-craft-bought-to-sell-at-a-profit", "v18-craft-bought-to-sell-even", "v18-craft-chain-to-sell-at-a-profit",
                     "v18-recipe-feeds-itself", "v18-recipes-in-a-circle"):
            with self.subTest(name=name):
                self.assertNotEqual(validate_crafting.economy(self.scenario(name)), [])


class CraftingEconomyTests(unittest.TestCase):
    """LOTE060-A: a conferência anti-arbitragem em cadeias compartilhadas do tamanho do teto. Antes de guardar os custos por item,
    ela não terminava."""

    def shared(self, made, each=249, top_sells=None, circle=False, base=3):
        """m0 se compra a `base`; cada nível usa os até quatro produtos anteriores. `made`: rendimento de cada nível."""
        offers = [{"item": "m0", "buy": base, "sell": None}]
        if top_sells is not None:
            offers.append({"item": "m64", "buy": None, "sell": top_sells})
        recipes = []
        for k in range(1, 65):
            used = [f"m{j}" for j in range(max(0, k - 4), k)] + (["m64"] if circle and k == 1 else [])
            recipes.append({"id": f"r{k}", "inputs": [{"item": i, "quantity": each} for i in used],
                            "output": {"item": f"m{k}", "quantity": made(k)}})
        return {"merchant": {"offers": offers}, "crafting": {"recipes": recipes}}

    def economy(self, scenario):
        import time

        import validate_crafting
        start = time.monotonic()
        problems = validate_crafting.economy(scenario)
        self.assertLess(time.monotonic() - start, 10)
        return problems

    def test_high_yields_are_accepted_in_time(self):
        for made, each in ((999, 999), (997, 991), (997, 1)):
            with self.subTest(made=made, each=each):
                self.assertEqual(self.economy(self.shared(lambda k: made, each)), [])

    def test_a_tie_at_the_end_is_refused_and_one_coin_less_is_not(self):
        def even(k):  # rende o que consome: toda unidade custa exatamente o material comprado
            return 249 * min(k, 4)

        self.assertEqual(len(self.economy(self.shared(even, top_sells=3))), 1)
        self.assertEqual(self.economy(self.shared(even, top_sells=2)), [])

    def test_a_circle_is_still_found(self):
        self.assertEqual(len(self.economy(self.shared(lambda k: 999, circle=True))), 64)

    def test_the_remembered_costs_belong_to_one_catalog(self):
        def even(k):
            return 249 * min(k, 4)

        self.assertEqual(self.economy(self.shared(even, top_sells=3, base=4)), [])  # aqui custa 4: vender a 3 perde
        self.assertEqual(len(self.economy(self.shared(even, top_sells=3, base=3))), 1)  # o mesmo nome de item, outro preço


class TravelEdgeTests(unittest.TestCase):
    """LOTE055-B-R1: de que altura a viagem parte quando o corpo só se encosta na beira de algo."""

    def brink(self, height, x, y, axis="none"):
        from validate_travel import Travelling
        walker = object.__new__(Travelling)
        walker.physics = v.load(v.ROOT / "fixtures" / "valid" / "travel-fight.json")["physics"]
        walker.terrain = {"base": 0, "surfaces": [
            {"x0": 0, "y0": 0, "x1": 8_000_000, "y1": 8_000_000, "axis": "none", "h0": 10_000, "h1": 10_000},
            {"x0": 1_000_000, "y0": 4_000_000, "x1": 3_000_000, "y1": 6_000_000, "axis": axis, "h0": 0 if axis == "y" else height, "h1": height}]}
        return walker.brink(x, y)

    def test_only_a_low_edge_beside_the_centre_counts(self):
        for name, expected, args in (
            ("beside the edge", 10_000, (411_000, 2_000_000, 3_850_000)),
            ("as high as a jump", 10_000, (985_992, 2_000_000, 3_850_000)),
            ("higher than a jump", None, (985_993, 2_000_000, 3_850_000)),
            ("no higher than a step", None, (310_000, 2_000_000, 3_850_000)),
            ("just above a step", 10_000, (310_001, 2_000_000, 3_850_000)),
            ("centre on the corner line", None, (411_000, 2_000_000, 4_000_000)),
            ("centre on top", None, (411_000, 2_000_000, 5_000_000)),
            ("only touching", None, (411_000, 2_000_000, 3_700_000)),
            ("on a walkable ramp", None, (2_000_000, 2_000_000, 5_000_000, "y")),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.brink(*args), expected)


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

    def test_a_published_save_is_accepted_only_as_historical(self):
        """LOTE055-B-R3: o save do LOTE055-A passa pelas regras dele, com aviso; adulterado, não passa por nenhuma."""
        published = (v.ROOT / "fixtures" / "saves" / "lot055a-attack-gave-up.json").read_bytes()
        digest = hashlib.sha256(published).hexdigest()
        self.assertEqual(digest, "a1e27d7700cd558630cb94c08ff4eb63f85194049d7d405534eacdf383231831")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.assertEqual(self.failures(published, digest), [])
        self.assertEqual(said.getvalue().count("HISTORICAL"), 1)

        document = v.loads(published.decode("utf-8"))
        self.assertNotEqual(v.check_replay(document), [])  # as regras de hoje dão outro resultado

        def hero(d, part="state"):
            return next(e for e in d[part]["entities"] if e["id"] == "hero")

        for name, edit in {
            "place": lambda d: hero(d).update(x=1_000_001),
            "health": lambda d: hero(d).update(health=1249),
            "origin": lambda d: hero(d, "origin").update(x=1_000_001),
            "event": lambda d: d["events"].pop(),
            "command": lambda d: d["commands"].pop(),
            "tick": lambda d: d["state"].update(random="1"),
        }.items():
            with self.subTest(name=name):
                changed = v.loads(published.decode("utf-8"))
                edit(changed)
                problems, _, historical = v.check_spatial_save(changed)
                self.assertNotEqual(problems, [])
                self.assertFalse(historical)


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


class PhysicsTests(unittest.TestCase):
    """LOTE-045-B: terreno, salto e colisão, recalculados pelo validador independente."""

    PHYSICS = {"gravity": 27_778, "jumpSpeed": 247_000, "maxFall": 400_000, "stepUp": 300_000, "stepDown": 300_000,
               "radius": 300_000, "maxGradient": 1000}

    def world(self, surfaces, commands, ticks, x=1_500_000, y=4_000_000, speed=5_555_556):
        entity = {"id": "hero", "x": x, "y": y, "speed": speed}
        return {"world": {"width": 8, "height": 8}, "simulation": {"recovery": 30, "reach": 500_000}, "skills": [], "seed": 1,
                "entities": [entity], "commands": commands, "ticks": ticks, "physics": dict(self.PHYSICS),
                "terrain": {"id": "t", "version": "0.1.0", "base": 0, "surfaces": surfaces}}

    def play(self, scenario):
        bodies = v.start_bodies(scenario)
        problems, _ = v.replay_motion(scenario, bodies, 0, 1, scenario["commands"], scenario["ticks"], [])
        return problems, bodies["hero"]

    @staticmethod
    def flat(x0, y0, x1, y1, h):
        return {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "axis": "none", "h0": h, "h1": h}

    def test_a_wall_stops_the_body_flush_and_the_other_axis_slides(self):
        wall = self.flat(3_000_000, 0, 3_500_000, 8_000_000, 3_000_000)
        problems, hero = self.play(self.world([wall], [{"tick": 0, "type": "steer", "entity": "hero", "heading": 32}], 60, y=2_000_000))
        self.assertEqual((problems, hero["x"], hero["restX"], hero["z"]), ([], 2_700_000, 0, 0))
        self.assertGreater(hero["y"], 4_000_000)

    def test_a_jump_goes_up_and_lands_on_the_ground_again(self):
        problems, hero = self.play(self.world([], [{"tick": 0, "type": "jump", "entity": "hero"}], 60))
        self.assertEqual((problems, hero["z"], hero["vz"], hero["grounded"]), ([], 0, 0, True))
        problems, hero = self.play(self.world([], [{"tick": 0, "type": "jump", "entity": "hero"}], 5))
        self.assertEqual((hero["grounded"], hero["vz"]), (False, 247_000 - 5 * 27_778))
        self.assertEqual(hero["z"], sum(247_000 - n * 27_778 for n in range(1, 6)))

    def test_jumping_in_the_air_is_reported(self):
        jumps = [{"tick": 0, "type": "jump", "entity": "hero"}, {"tick": 3, "type": "jump", "entity": "hero"}]
        self.assertEqual(len(self.play(self.world([], jumps, 10))[0]), 1)

    def test_a_step_is_climbed_and_a_steeper_ramp_is_not(self):
        steer = [{"tick": 0, "type": "steer", "entity": "hero", "heading": 0}]
        _, hero = self.play(self.world([self.flat(3_000_000, 0, 8_000_000, 8_000_000, 300_000)], steer, 120))
        self.assertEqual((hero["x"], hero["z"]), (7_500_000, 300_000))
        ramp = {"x0": 3_000_000, "y0": 0, "x1": 5_000_000, "y1": 8_000_000, "axis": "x", "h0": 0, "h1": 3_000_000}
        _, hero = self.play(self.world([ramp], steer, 120))
        self.assertEqual((hero["x"], hero["z"]), (2_700_000, 0))
        ramp["h1"] = 500_000
        _, hero = self.play(self.world([ramp], steer, 120))
        self.assertEqual(hero["x"], 7_500_000)

    def test_nothing_crosses_a_thin_wall_even_at_the_top_speed(self):
        wall = self.flat(4_000_000, 0, 4_050_000, 8_000_000, 3_000_000)
        for heading in range(0, 256, 8):
            with self.subTest(heading=heading):
                _, hero = self.play(self.world([wall], [{"tick": 0, "type": "steer", "entity": "hero", "heading": heading}], 20,
                                               x=1_000_000, speed=100_000_000))
                self.assertLessEqual(hero["x"], 3_700_000)

    def test_a_changed_height_is_reported(self):
        scenario = self.world([], [{"tick": 0, "type": "jump", "entity": "hero"}], 5)
        bodies = v.start_bodies(scenario)
        _, random = v.replay_motion(scenario, bodies, 0, 1, scenario["commands"], 5, [])
        good = {"tick": 5, "random": str(random), "entities": [{"id": "hero", **bodies["hero"]}], "events": []}
        self.assertEqual(v.check_field(scenario, good), [])
        for key, value in (("z", good["entities"][0]["z"] + 1), ("vz", 0), ("grounded", True)):
            with self.subTest(key=key):
                self.assertEqual(len(v.check_field(scenario, {**good, "entities": [{**good["entities"][0], key: value}]})), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
