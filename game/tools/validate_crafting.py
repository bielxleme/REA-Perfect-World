"""Fabricação com um NPC artesão (LOTE060-A), reescrita a partir da especificação, sem usar o código C#.

Estende o replay da viagem. Fabricar exige a conversa aberta com o NPC da receita, estar perto dele e o número do pedido ser o seguinte ao
da última fabricação concluída. Os materiais saem das pilhas guardadas — nunca do que está no corpo, nem do que uma missão em andamento
ainda vai recolher — e o produto precisa caber depois que eles saem. Uma recusa não muda nada. Não há taxa em Ouro. Receitas EXPERIMENTAIS.
"""
import copy
from fractions import Fraction

from validate_travel import Travelling


def economy(scenario):
    """Por que as receitas permitiriam Ouro sem fim: voltas entre receitas, ou uma que transforma só Ouro em mais Ouro. Frações exatas."""
    offers, recipes = scenario["merchant"]["offers"], scenario["crafting"]["recipes"]
    bought, sold, problems = {}, {}, []
    for offer in offers:
        item = offer["item"]
        if offer["buy"] is not None:
            bought[item] = min(offer["buy"], bought.get(item, offer["buy"]))
        if offer["sell"] is not None:
            sold[item] = max(offer["sell"], sold.get(item, 0))

    known = {}  # item -> custo já calculado; vale só para este catálogo, e só entra quem não passa por volta nenhuma

    def price(item, above):
        """O menor Ouro que compra ou fabrica uma unidade, ou None quando ela exige esforço. ValueError numa volta."""
        if item in known:
            return known[item]
        if item in above:
            raise ValueError(item)
        ways = [Fraction(bought[item])] if item in bought else []
        for recipe in recipes:
            if recipe["output"]["item"] == item:
                total = batch(recipe, above | {item})
                if total is not None:
                    ways.append(total / recipe["output"]["quantity"])
        known[item] = min(ways, default=None)
        return known[item]

    def batch(recipe, above):
        costs = [(price(i["item"], above), i["quantity"]) for i in recipe["inputs"]]  # todas, para achar voltas
        return None if any(c is None for c, _ in costs) else sum(c * n for c, n in costs)

    for recipe in recipes:
        output = recipe["output"]
        try:
            total = batch(recipe, {output["item"]})
        except ValueError:
            problems.append(f"recipe {recipe['id']} is part of a circle")
            continue
        if total is not None and sold.get(output["item"], 0) * output["quantity"] >= total:
            problems.append(f"recipe {recipe['id']} turns {total} gold into {sold[output['item']] * output['quantity']}")
    return problems


class Crafting(Travelling):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        self.recipes = {r["id"]: r for r in scenario["crafting"]["recipes"]}
        for sheet in self.sheet.values():
            if sheet["journal"] is not None:
                sheet["journal"].setdefault("crafts", 0)

    def command(self, tick, c):
        if c["type"] != "craft":
            return super().command(tick, c)
        name = c["entity"]
        journal = self.sheet[name]["journal"] if name in self.alive else None
        talk = journal and journal["talk"]
        if (talk and self.beside(name, talk["npc"]) and c["request"] == journal["crafts"] + 1
                and self.craft(tick + 1, name, talk["npc"], c["recipe"])):
            journal["crafts"] += 1
            return []
        return [f"{name} accepted craft at {tick}"]

    def reserved(self, name, item):
        """O que as missões em andamento ainda vão recolher; as não aceitas e as lições não reservam nada."""
        return sum(goal["count"] for entry in self.sheet[name]["journal"]["quests"] if entry["status"] == "active"
                   for goal in self.quests[entry["id"]]["objectives"] if goal["kind"] == "collect" and goal["targets"][0] == item)

    def craft(self, at, name, npc, recipe_id):
        recipe = self.recipes.get(recipe_id)
        if recipe is None or recipe["npc"] != npc or "crafter" not in self.npcs[npc]["roles"]:
            return False
        if not all(self.holds(name, condition) for condition in recipe["when"]):
            return False
        if any(self.held(name, i["item"]) - self.reserved(name, i["item"]) < i["quantity"] for i in recipe["inputs"]):
            return False
        sheet, output = self.sheet[name], recipe["output"]
        before = copy.deepcopy(sheet["stock"])
        for taken in recipe["inputs"]:
            self.withdraw(name, taken["item"], taken["quantity"])
        if not self.fit(name, sheet["stock"], output["item"], output["quantity"]):
            sheet["stock"] = before
            return False
        self.note(at, "item-crafted", name, npc=npc, recipe=recipe_id, taken=[dict(i) for i in recipe["inputs"]],
                  item=output["item"], quantity=output["quantity"])
        return True
