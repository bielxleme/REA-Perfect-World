"""NPCs, diálogos e missões (LOTE-049-A), reescritos a partir da especificação, sem usar o código C#.

Estende o replay das recompensas: cada conversa, escolha, saída, abandono e resgate é refeito aqui (alcance, condições, consequências,
objetivos de interação, derrota e coleta, entrega uma vez só e recompensa inteira ou pendente inteira), e um comando que o Core não
devia ter aceitado é acusado. O diário de cada personagem e os eventos precisam ser os mesmos do resultado. Parâmetros EXPERIMENTAIS.
"""
import copy

import validate_contracts as contracts
from validate_loot import MAX_GOLD, Looting

ORDERS = ("talk", "choose", "leave", "abandon", "claim")


class Questing(Looting):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        lore = scenario["lore"]
        self.reach = lore["range"]
        self.npcs = {n["id"]: dict(n, z=contracts.support(self.terrain, self.physics, n["x"], n["y"])) for n in lore["npcs"]}
        self.npc_blocks = [(n["x"], n["y"]) for n in self.npcs.values()]
        self.dialogues = {d["id"]: d for d in lore["dialogues"]}
        self.quests = {q["id"]: q for q in lore["quests"]}
        self.sequence = [q["id"] for q in lore["quests"]]
        saved = {} if state is None else {e["id"]: e for e in state["entities"]}
        for name, sheet in self.sheet.items():
            old = saved.get(name)
            fresh = {"quests": [], "talk": None} if self.kind[name] == "character" else None
            sheet["journal"] = copy.deepcopy(old["journal"]) if old else fresh

    def shown(self, sheet):
        return {**super().shown(sheet), "journal": sheet["journal"]}

    # --- estado de uma missão ---

    def entry(self, name, quest):
        return next((e for e in self.sheet[name]["journal"]["quests"] if e["id"] == quest), None)

    def held(self, name, item):
        return sum(i["quantity"] for i in self.sheet[name]["stock"]["items"] if i["slot"] is None and i["item"] == item)

    def current(self, name, quest, entry, k):
        goal = quest["objectives"][k]
        return min(goal["count"], self.held(name, goal["targets"][0]) if goal["kind"] == "collect" else entry["progress"][k])

    def status(self, name, quest_id):
        quest, entry = self.quests[quest_id], self.entry(name, quest_id)
        if entry is None:
            level = self.stats(self.sheet[name])["level"]
            done = all((self.entry(name, r) or {}).get("status") == "done" for r in quest["requires"])
            return "available" if level >= quest["level"] and done else "locked"
        if entry["status"] == "active":
            complete = all(self.current(name, quest, entry, k) >= g["count"] for k, g in enumerate(quest["objectives"]))
            return "ready" if complete else "active"
        return entry["status"]

    def holds(self, name, condition):
        if condition["kind"] == "level":
            return self.stats(self.sheet[name])["level"] >= condition["min"]
        if condition["kind"] == "quest":
            return self.status(name, condition["quest"]) in condition["is"]
        return self.held(name, condition["item"]) >= condition["min"]

    def put(self, name, entry):
        journal = self.sheet[name]["journal"]
        rest = [e for e in journal["quests"] if e["id"] != entry["id"]] + [entry]
        journal["quests"] = sorted(rest, key=lambda e: self.sequence.index(e["id"]))

    def beside(self, name, npc):
        """Ao alcance de conversa: distância em 3D até o NPC, no chão onde ele está."""
        body, spot = self.bodies[name], self.npcs[npc]
        return sum((body[axis] - spot[axis]) ** 2 for axis in "xyz") <= self.reach ** 2

    def advance(self, tick, name, counts):
        for entry in [e for e in self.sheet[name]["journal"]["quests"] if e["status"] == "active"]:
            quest, changed = self.quests[entry["id"]], dict(entry, progress=list(entry["progress"]))
            moved = False
            for k, goal in enumerate(quest["objectives"]):
                if goal["kind"] != "collect" and changed["progress"][k] < goal["count"] and counts(goal):
                    changed["progress"][k] += 1
                    moved = True
                    self.note(tick, "quest-progressed", name, quest=quest["id"], objective=k, value=changed["progress"][k])
            if moved:
                self.put(name, changed)

    # --- derrota: conta para quem derrubou ---

    def hit(self, tick, name, target, power, skill, attack=None):
        standing = self.sheet[target]["health"] > 0
        super().hit(tick, name, target, power, skill, attack)
        if standing and self.sheet[target]["health"] == 0 and self.sheet[name]["journal"] is not None:
            self.advance(tick + 1, name, lambda goal: goal["kind"] == "defeat" and target in goal["targets"])

    # --- pedidos ---

    def command(self, tick, c):
        if c["type"] not in ORDERS:
            return super().command(tick, c)
        kind, name, at = c["type"], c["entity"], tick + 1
        refused = [f"{name} accepted {kind} at {tick}"]
        if name not in self.alive or self.sheet[name]["journal"] is None:
            return refused
        journal = self.sheet[name]["journal"]
        if kind == "talk":
            npc = c["npc"]
            if npc not in self.npcs or not self.beside(name, npc):
                return refused
            if journal["talk"]:
                self.note(at, "talk-ended", name, npc=journal["talk"]["npc"], reason="left")
            first = self.dialogues[self.npcs[npc]["dialogue"]]["nodes"][0]["id"]
            journal["talk"] = {"npc": npc, "node": first}
            self.note(at, "talked", name, npc=npc, node=first)
            self.advance(at, name, lambda goal: goal["kind"] == "interact" and goal["targets"][0] == npc)
            return []
        if kind == "leave":
            if not journal["talk"]:
                return refused
            self.note(at, "talk-ended", name, npc=journal["talk"]["npc"], reason="left")
            journal["talk"] = None
            return []
        if kind == "abandon":
            entry = self.entry(name, c["quest"])
            if entry is None or entry["status"] != "active":
                return refused
            self.note(at, "quest-abandoned", name, quest=c["quest"])
            journal["quests"] = [e for e in journal["quests"] if e is not entry]
            return []
        if kind == "claim":
            entry = self.entry(name, c["quest"])
            return [] if entry and entry["status"] == "pending" and self.pay(at, name, c["quest"]) is None else refused
        return self.choose(at, name, c["option"], refused)

    def choose(self, at, name, chosen, refused):
        talk = self.sheet[name]["journal"]["talk"]
        if not talk or not self.beside(name, talk["npc"]):
            return refused
        node = next(n for n in self.dialogues[self.npcs[talk["npc"]]["dialogue"]]["nodes"] if n["id"] == talk["node"])
        option = next((o for o in node["options"] if o["id"] == chosen), None)
        if option is None or not all(self.holds(name, w) for w in option["when"]):
            return refused
        # uma recusa no meio desfaz a escolha inteira: guarda a ficha e os eventos e devolve se algo falhar
        saved, events = copy.deepcopy(self.sheet[name]), len(self.events)
        self.note(at, "chose", name, npc=talk["npc"], node=node["id"], option=option["id"])
        for then in option["then"]:
            if not self.consequence(at, name, talk["npc"], then):
                self.sheet[name] = saved
                del self.events[events:]
                return refused
        journal = self.sheet[name]["journal"]
        if option["next"] is None:
            journal["talk"] = None
            self.note(at, "talk-ended", name, npc=talk["npc"], reason="closed")
        else:
            journal["talk"] = {"npc": talk["npc"], "node": option["next"]}
            self.note(at, "talked", name, npc=talk["npc"], node=option["next"])
        return []

    def consequence(self, at, name, npc, then):
        """Uma consequência da opção escolhida; False se o Core não devia tê-la aceitado."""
        quest, status = self.quests[then["quest"]], self.status(name, then["quest"])
        if then["kind"] == "accept":
            if status != "available" or quest["giver"] != npc:
                return False
            self.put(name, {"id": quest["id"], "status": "active", "progress": [0] * len(quest["objectives"])})
            self.note(at, "quest-accepted", name, quest=quest["id"])
            return True
        if then["kind"] == "deliver":
            if status != "ready" or quest["receiver"] != npc:
                return False
            self.deliver(at, name, quest, npc)
            return True
        return status == "pending" and self.pay(at, name, quest["id"]) is None

    def withdraw(self, name, item, left):
        """Tira das pilhas guardadas, na ordem em que estão; quem chama já conferiu que há bastante."""
        stock = self.sheet[name]["stock"]
        for piece in [i for i in stock["items"] if i["slot"] is None and i["item"] == item]:
            if left == 0:
                break
            used = min(left, piece["quantity"])
            piece["quantity"] -= used
            if piece["quantity"] == 0:
                stock["items"].remove(piece)
            left -= used

    def deliver(self, at, name, quest, npc):
        taken = []
        for goal in [g for g in quest["objectives"] if g["kind"] == "collect"]:
            self.withdraw(name, goal["targets"][0], goal["count"])
            taken.append({"item": goal["targets"][0], "quantity": goal["count"]})
        self.note(at, "quest-delivered", name, quest=quest["id"], npc=npc, taken=taken)
        reason = self.pay(at, name, quest["id"])
        if reason is not None:
            self.note(at, "reward-withheld", name, quest=quest["id"], reason=reason)
            self.put(name, dict(self.entry(name, quest["id"]), status="pending"))

    def pay(self, at, name, quest_id):
        """A recompensa inteira, ou o motivo de não caber (nada muda nesse caso)."""
        sheet, reward = self.sheet[name], self.quests[quest_id]["reward"]
        if sheet["gold"] > MAX_GOLD - reward["gold"]:
            return "limit"
        trial = copy.deepcopy(sheet["stock"])
        if not all(self.fit(name, trial, p["item"], p["quantity"]) for p in reward["items"]):
            return "full"
        sheet["stock"] = trial
        sheet["gold"] += reward["gold"]
        self.put(name, dict(self.entry(name, quest_id), status="done"))
        self.note(at, "quest-rewarded", name, quest=quest_id, experience=str(reward["experience"]), earned=reward["gold"],
                  items=[dict(p) for p in reward["items"]], gold=str(sheet["gold"]))
        if reward["experience"] > 0:
            level = self.stats(sheet)["level"]
            sheet["experience"] += reward["experience"]
            self.note(at, "gained", name, amount=str(reward["experience"]), total=str(sheet["experience"]))
            if self.stats(sheet)["level"] > level:
                self.fill(sheet)
                self.note(at, "leveled", name, level=str(self.stats(sheet)["level"]))
        return None

    # --- fim do tick: quem se afastou ou caiu encerra a conversa ---

    def close(self, tick):
        super().close(tick)
        for name in self.ids:
            journal = self.sheet[name]["journal"]
            if journal and journal["talk"] and (name not in self.alive or not self.beside(name, journal["talk"]["npc"])):
                self.note(tick, "talk-ended", name, npc=journal["talk"]["npc"], reason="away" if name in self.alive else "defeated")
                journal["talk"] = None
