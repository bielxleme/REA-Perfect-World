"""Regeneração natural e retorno a um ponto seguro (LOTE-050-A), reescritos a partir da especificação, sem usar o código C#.

Estende o replay das missões. No fim de cada tick, depois das conversas: quem está de pé regenera no pulso (a mesma taxa em
combate e fora dele, mudada só por modificadores de recovery); quem caiu recebe a hora da volta e, chegada a hora, volta no ponto
desbloqueado mais próximo de onde caiu (empate pelo id), se o lugar estiver livre, com a fração da vida máxima, a energia de antes,
as recargas e os modificadores que tinha. Só o dano periódico sobre ele acaba na queda. Parâmetros EXPERIMENTAIS.
"""
import copy

import validate_contracts as contracts
from validate_abilities import half_up
from validate_quests import Questing


class Reviving(Questing):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        vitality = scenario["vitality"]
        self.regeneration, self.revival = vitality["regeneration"], vitality["revival"]
        self.havens = [dict(h, z=contracts.support(self.terrain, self.physics, h["x"], h["y"])) for h in vitality["havens"]]
        initial = [h["id"] for h in vitality["havens"] if h["unlocked"]]
        saved = {} if state is None else {e["id"]: e for e in state["entities"]}
        for name, sheet in self.sheet.items():
            old = saved.get(name)
            fresh = {"revive": 0, "havens": list(initial)} if self.kind[name] == "character" else None
            sheet["vitals"] = copy.deepcopy(old["vitals"]) if old else fresh

    def shown(self, sheet):
        return {**super().shown(sheet), "vitals": sheet["vitals"]}

    # --- a queda não zera recargas nem limpa modificadores de quem volta ---

    def kill(self, tick, by):
        kept = {name: self.fighters[name]["cooldowns"] for name in self.ids if self.sheet[name]["vitals"] is not None}
        fallen = super().kill(tick, by)
        for name in fallen:
            if name in kept:
                self.fighters[name]["cooldowns"] = kept[name]
        return fallen

    def settle(self):
        for name, sheet in self.sheet.items():
            down = name not in self.alive
            keeps = sheet["vitals"] is not None
            sheet["effects"] = [e for e in sheet["effects"] if (
                (not down and e["source"] in self.alive) if self.spec(e)["kind"] == "dot" else (not down or keeps))]

    # --- fim do tick ---

    def recovered(self, sheet, amount):
        percent = 100
        for active in sheet["effects"]:
            spec = self.spec(active)
            if spec["kind"] in ("buff", "debuff") and spec.get("stat") == "recovery":
                percent += (1 if spec["kind"] == "buff" else -1) * spec["power"] * active["stacks"]
        return half_up(amount * max(percent, 0), 100)

    def regenerate(self, name):
        sheet = self.sheet[name]
        stats = self.stats(sheet)
        for key, limit, amount in (("health", stats["maxHealth"], self.regeneration["life"]), ("energy", stats["maxEnergy"], self.regeneration["energy"])):
            if sheet[key] < limit:
                sheet[key] = min(limit, sheet[key] + self.recovered(sheet, amount))

    def revive(self, tick, name):
        sheet, body, r = self.sheet[name], self.bodies[name], self.physics["radius"]
        open_havens = [h for h in self.havens if h["id"] in sheet["vitals"]["havens"]]
        haven = min(open_havens, key=lambda h: ((h["x"] - body["x"]) ** 2 + (h["y"] - body["y"]) ** 2, h["id"]))
        x, y = haven["x"], haven["y"]
        if any(other != name and other in self.alive and abs(b["x"] - x) < 2 * r and abs(b["y"] - y) < 2 * r for other, b in self.bodies.items()):
            return
        if any(abs(n["x"] - x) < 2 * r and abs(n["y"] - y) < 2 * r for n in self.npcs.values()):
            return
        health = max(1, half_up(self.stats(sheet)["maxHealth"] * self.revival["life"], 1000))
        sheet["health"] = health
        sheet["vitals"]["revive"] = 0
        body.update(x=x, y=y, z=haven["z"], restX=0, restY=0, heading=haven["heading"], moving=False, readyAt=tick, vz=0, grounded=True)
        self.alive.add(name)
        self.targets[name] = None
        for other in self.ids:
            if self.targets[other] == name:
                self.targets[other] = None
        old = self.fighters[name]
        self.fighters[name] = dict(self.blank(old["life"] + 1), cooldowns=old["cooldowns"])
        self.note(tick, "revived", name, haven=haven["id"], health=health)

    def close(self, tick):
        super().close(tick)
        pulse = tick % self.regeneration["interval"] == 0
        for name in self.ids:
            vitals = self.sheet[name]["vitals"]
            if vitals is None:
                continue
            if name in self.alive:
                if pulse:
                    self.regenerate(name)
                continue
            if vitals["revive"] == 0:
                vitals["revive"] = tick + self.revival["delay"]
            if tick >= vitals["revive"]:
                self.revive(tick, name)
