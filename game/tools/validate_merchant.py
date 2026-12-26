"""Compra e venda com um NPC mercador (LOTE053), reescritas a partir da especificação, sem usar o código C#.

Estende o replay do aprendizado. Negociar exige a conversa aberta com o mercador, estar perto dele e o número do pedido ser o seguinte
ao da última negociação concluída. A compra cobra tudo e guarda tudo; a venda sai de uma pilha guardada, nunca do que está no corpo, do
que o catálogo bloqueia ou do que uma missão em andamento ainda vai recolher. Uma recusa não muda nada. O estoque não acaba e não faz
parte do estado. Preços EXPERIMENTAIS.
"""
import copy

from validate_loot import MAX_GOLD
from validate_trainer import Teaching

MAX_DEAL = 999


class Trading(Teaching):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        self.goods = {o["id"]: o for o in scenario["merchant"]["offers"]}
        self.locked = {entry["item"] for entry in scenario["merchant"]["locked"]}
        for sheet in self.sheet.values():
            if sheet["journal"] is not None:
                sheet["journal"].setdefault("trades", 0)

    def command(self, tick, c):
        if c["type"] not in ("buy", "sell"):
            return super().command(tick, c)
        name = c["entity"]
        journal = self.sheet[name]["journal"] if name in self.alive else None
        talk = journal and journal["talk"]
        if (talk and self.beside(name, talk["npc"]) and "merchant" in self.npcs[talk["npc"]]["roles"] and c["request"] == journal["trades"] + 1
                and 1 <= c["quantity"] <= MAX_DEAL and getattr(self, c["type"])(tick + 1, name, talk["npc"], c)):
            journal["trades"] += 1
            return []
        return [f"{name} accepted {c['type']} at {tick}"]

    def buy(self, at, name, npc, c):
        offer, sheet, count = self.goods.get(c["offer"]), self.sheet[name], c["quantity"]
        if offer is None or offer["npc"] != npc or offer["buy"] is None or sheet["gold"] < offer["buy"] * count:
            return False
        trial, left, limit = copy.deepcopy(sheet["stock"]), count, self.items[offer["item"]]["stack"]
        while left:
            part = min(left, limit)
            if not self.fit(name, trial, offer["item"], part):
                return False
            left -= part
        sheet["stock"] = trial
        sheet["gold"] -= offer["buy"] * count
        self.dealt(at, "item-bought", name, npc, {"offer": offer["id"]}, offer["item"], count, offer["buy"])
        return True

    def sell(self, at, name, npc, c):
        sheet, count = self.sheet[name], c["quantity"]
        piece = next((i for i in sheet["stock"]["items"] if i["uid"] == c["uid"]), None)
        if piece is None or piece["slot"] is not None or piece["item"] in self.locked or count > piece["quantity"]:
            return False
        item = piece["item"]
        price = next((o["sell"] for o in self.goods.values() if o["npc"] == npc and o["item"] == item), None)
        awaited = sum(goal["count"] for entry in sheet["journal"]["quests"] if entry["status"] == "active"
                      for goal in self.quests[entry["id"]]["objectives"] if goal["kind"] == "collect" and goal["targets"][0] == item)
        if price is None or self.held(name, item) - count < awaited or sheet["gold"] + price * count > MAX_GOLD:
            return False
        piece["quantity"] -= count
        if piece["quantity"] == 0:
            sheet["stock"]["items"].remove(piece)
        sheet["gold"] += price * count
        self.dealt(at, "item-sold", name, npc, {"uid": c["uid"]}, item, count, price)
        return True

    def dealt(self, at, kind, name, npc, subject, item, count, price):
        self.note(at, kind, name, npc=npc, **subject, item=item, quantity=count, price=price, total=price * count, gold=str(self.sheet[name]["gold"]))
