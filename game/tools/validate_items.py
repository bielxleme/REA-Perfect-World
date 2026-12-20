"""Itens por instância (LOTE-048-A), reescritos a partir da especificação, sem usar o código C#.

Estende o replay das habilidades: cada comando de item é refeito aqui (identidade, quantidade, lugar, intervalo, bônus, vida e
energia), e um comando que o Core não devia ter aceitado é acusado. A cada comando, nada pode surgir nem sumir: só consumir tira
uma unidade. Parâmetros EXPERIMENTAIS.
"""
import json
from collections import Counter

from validate_abilities import Casting

ORDERS = ("equip", "unequip", "use", "move-item", "split-item")


class Carrying(Casting):
    def definitions(self, scenario):
        self.slots = {s["id"]: s["accepts"] for s in scenario["items"]["slots"]}
        self.interval = scenario["items"]["interval"]
        return {i["id"]: i for i in scenario["items"]["entries"]}

    def carried(self, entity, old):
        if old:
            return {"stock": json.loads(json.dumps(old["inventory"]))}
        piles = entity["inventory"]["items"]
        return {"stock": {"capacity": entity["inventory"]["capacity"], "minted": len(piles), "readyAt": 0, "items": [
            {"uid": f"{entity['id']}:{n + 1}", "item": p["item"], "quantity": p["quantity"], "slot": None, "space": n} for n, p in enumerate(piles)]}}

    def bonuses(self, sheet):
        return [self.items[i["item"]]["bonus"] for i in sheet["stock"]["items"] if i["slot"]]

    def shown(self, sheet):
        return {"inventory": sheet["stock"]}

    def spec(self, active):
        source = self.catalog.get(active["ability"]) or self.items[active["ability"]]
        return source["effects"][active["index"]]

    # --- comandos ---

    def command(self, tick, c):
        if c["type"] not in ORDERS:
            return super().command(tick, c)
        name = c["entity"]
        if name not in self.alive:
            return [f"{name} used items at {tick} after falling"]
        stock = self.sheet[name]["stock"]
        before = self.owned(stock)
        problem = self.slow(tick, name, stock, c) if c["type"] in ("equip", "unequip", "use") else self.arrange(tick, name, stock, c)
        stock["items"].sort(key=lambda i: (i["slot"] is not None, -1 if i["space"] is None else i["space"], i["slot"] or ""))
        after = self.owned(stock)
        lost = before - after
        if after - before or sum(lost.values()) != (c["type"] == "use" and not problem):
            problem = problem or "items appeared or vanished"
        return [f"{name} accepted {c['type']} at {tick}: {problem}"] if problem else []

    @staticmethod
    def owned(stock):
        total = Counter()
        for i in stock["items"]:
            total[i["item"]] += i["quantity"]
        return total

    @staticmethod
    def stored(stock, uid):
        return next((i for i in stock["items"] if i["uid"] == uid and i["slot"] is None), None)

    @staticmethod
    def at(stock, space):
        return next((i for i in stock["items"] if i["space"] == space), None)

    def said(self, tick, kind, name, piece, **fields):
        self.note(tick + 1, f"item-{kind}", name, uid=piece["uid"], item=piece["item"], **fields)

    def arrange(self, tick, name, stock, c):
        piece, space = self.stored(stock, c["uid"]), c["space"]
        if piece is None or space >= stock["capacity"]:
            return "no such item or space"
        there = self.at(stock, space)
        if c["type"] == "split-item":
            if there or c["quantity"] >= piece["quantity"]:
                return "bad split"
            piece["quantity"] -= c["quantity"]
            stock["minted"] += 1
            part = {"uid": f"{name}:{stock['minted']}", "item": piece["item"], "quantity": c["quantity"], "slot": None, "space": space}
            stock["items"].append(part)
            self.said(tick, "divided", name, part, **{"from": piece["uid"], "quantity": c["quantity"], "space": space})
            return None
        if there is piece:
            return "moved to its own space"
        limit = self.items[piece["item"]]["stack"]
        if there and there["item"] == piece["item"] and limit > 1:
            moved = min(piece["quantity"], limit - there["quantity"])
            if moved == 0:
                return "full pile"
            there["quantity"] += moved
            piece["quantity"] -= moved
            if piece["quantity"] == 0:
                stock["items"].remove(piece)
            self.said(tick, "merged", name, piece, into=there["uid"], quantity=moved)
            return None
        old = piece["space"]
        piece["space"] = space
        self.said(tick, "moved", name, piece, space=space)
        if there:
            there["space"] = old
            self.said(tick, "moved", name, there, space=old)
        return None

    def slow(self, tick, name, stock, c):
        if tick < stock["readyAt"] or self.fighters[name]["stage"] == "windup":
            return "too soon"
        stock["readyAt"] = tick + self.interval
        if c["type"] == "use":
            return self.consume(tick, name, stock, c)
        sheet, slot = self.sheet[name], c["slot"]
        worn = next((i for i in stock["items"] if i["slot"] == slot), None)
        if c["type"] == "unequip":
            free = [space for space in range(stock["capacity"]) if self.at(stock, space) is None]
            if not worn or not free:
                return "nothing worn or no room"
            worn.update(slot=None, space=free[0])
            self.said(tick, "unequipped", name, worn, slot=slot, space=free[0])
        else:
            piece = self.stored(stock, c["uid"])
            if piece is None or slot not in self.slots or self.items[piece["item"]]["fits"] != self.slots[slot] \
                    or self.items[piece["item"]]["level"] > self.stats(sheet)["level"]:
                return "cannot be worn"
            if worn:
                worn.update(slot=None, space=piece["space"])
                self.said(tick, "unequipped", name, worn, slot=slot, space=piece["space"])
            piece.update(slot=slot, space=None)
            self.said(tick, "equipped", name, piece, slot=slot)
        stats = self.stats(sheet)
        sheet.update(health=min(sheet["health"], stats["maxHealth"]), energy=min(sheet["energy"], stats["maxEnergy"]))
        return None

    def consume(self, tick, name, stock, c):
        piece, sheet = self.stored(stock, c["uid"]), self.sheet[name]
        if piece is None or self.items[piece["item"]]["category"] != "consumable" or self.items[piece["item"]]["level"] > self.stats(sheet)["level"]:
            return "cannot be consumed"
        first, before = len(self.events), (sheet["health"], sheet["energy"])
        effects = self.items[piece["item"]]["effects"]
        for index, effect in enumerate(effects):
            if effect["kind"] == "heal":
                self.heal(tick, name, name, effect["power"], piece["item"])
            elif effect["kind"] == "buff":
                self.afflict(tick, name, name, piece["item"], index, effect)
            elif effect["kind"] == "health":
                sheet["health"] = min(self.stats(sheet)["maxHealth"], sheet["health"] + effect["amount"])
                self.note(tick + 1, "healed", name, skill=piece["item"], amount=effect["amount"], health=sheet["health"])
            else:
                sheet["energy"] = min(self.stats(sheet)["maxEnergy"], sheet["energy"] + effect["amount"])
        if (sheet["health"], sheet["energy"]) == before and all(e["kind"] != "buff" for e in effects):
            return "nothing to restore"
        piece["quantity"] -= 1
        if piece["quantity"] == 0:
            stock["items"].remove(piece)
        self.events.insert(first, {"tick": tick + 1, "type": "item-used", "entity": name, "uid": piece["uid"], "item": piece["item"],
                                   "quantity": piece["quantity"], "health": sheet["health"], "energy": sheet["energy"]})
        return None
