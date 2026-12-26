"""Aprendizado com um NPC instrutor (LOTE052), reescrito a partir da especificação, sem usar o código C#.

Estende o replay da vitalidade. Aprender exige a conversa aberta com o instrutor daquela oferta, estar perto dele, ainda não saber a
habilidade, cumprir os requisitos, ter vaga (16) e pagar tudo, Ouro e itens guardados. O pedido direto e a opção de diálogo usam a
mesma regra; uma recusa não muda nada, nem uma escolha que já tinha feito outra coisa. Preços e níveis EXPERIMENTAIS.
"""
from validate_vitality import Reviving

MAX_LEARNED = 16


class Teaching(Reviving):
    def __init__(self, scenario, bodies, alive, random, state=None):
        super().__init__(scenario, bodies, alive, random, state)
        self.offers = {o["id"]: o for o in scenario["trainer"]["offers"]}

    def teach(self, at, name, npc, wanted):
        """Cobra e ensina, ou devolve False sem ter mudado nada."""
        offer, sheet = self.offers.get(wanted), self.sheet[name]
        if (offer is None or offer["npc"] != npc or "trainer" not in self.npcs[npc]["roles"] or offer["ability"] in sheet["learned"]
                or not all(self.holds(name, w) for w in offer["when"]) or len(sheet["learned"]) >= MAX_LEARNED
                or sheet["gold"] < offer["gold"] or any(self.held(name, p["item"]) < p["quantity"] for p in offer["items"])):
            return False
        for price in offer["items"]:
            self.withdraw(name, price["item"], price["quantity"])
        sheet["gold"] -= offer["gold"]
        sheet["learned"].append(offer["ability"])
        self.note(at, "ability-learned", name, npc=npc, offer=offer["id"], ability=offer["ability"], paid=offer["gold"],
                  taken=[dict(p) for p in offer["items"]], gold=str(sheet["gold"]))
        return True

    def command(self, tick, c):
        if c["type"] != "learn":
            return super().command(tick, c)
        name = c["entity"]
        journal = self.sheet[name]["journal"] if name in self.alive else None
        talk = journal and journal["talk"]
        if talk and self.beside(name, talk["npc"]) and self.teach(tick + 1, name, talk["npc"], c["offer"]):
            return []
        return [f"{name} accepted learn at {tick}"]

    def consequence(self, at, name, npc, then):
        return self.teach(at, name, npc, then["offer"]) if then["kind"] == "learn" else super().consequence(at, name, npc, then)
