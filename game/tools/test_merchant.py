"""Comprar e vender com a Mercadora Tessa no Vale, de ponta a ponta, com processos reais (LOTE053).

Uso: python -I -B tools/test_merchant.py <dotnet> <pasta-de-saída>
Deixa em <pasta-de-saída> merchant-result.json, merchant-saves.db e merchant-migration.db para o validador independente. Só dados
sintéticos e tempo simulado.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_trainer as trainer  # noqa: E402  (ajusta os módulos anteriores; o que segue os ajusta de novo)
import test_vitality as vitality  # noqa: E402
import test_quests as quests  # noqa: E402
import test_world as world  # noqa: E402
import test_behaviour as behaviour  # noqa: E402
import test_client as base  # noqa: E402
import test_spatial as flat  # noqa: E402
import validate_contracts as contracts  # noqa: E402
from test_client import STATE, check, decoded, rows  # noqa: E402

SCENARIO = base.GAME / "client" / "region-merchant-scenario.json"
VALIDATOR = contracts.validator("client-response-0.15.schema.json", ("scenario-0.15.schema.json",))
RESULT, act = behaviour.RESULT, behaviour.act
START = json.loads(SCENARIO.read_text(encoding="utf-8"))
GOODS = {o["id"]: o for o in START["merchant"]["offers"]}
PAID = {o["item"]: o["sell"] for o in GOODS.values()}
TESSA = next(n for n in START["lore"]["npcs"] if n["id"] == "tessa")
OLDER = {"trainer": (trainer.SCENARIO, trainer.VALIDATOR), "vitality": (trainer.OLD, vitality.VALIDATOR)}  # 0.13.0 e 0.12.0
M = 1_000_000
quests.NPCS["tessa"] = TESSA
quests.LORE += ("itembought", "itemsold")


AROUND = (12.0, 42.6)  # entre a Ilda e a Tessa há um objeto do acampamento, e `go` anda em linha reta


class Session(trainer.Session):
    def near(self, npc):
        """Entre as duas, o herói contorna o objeto do caminho."""
        if npc in ("ilda", "tessa") and self.distance(*AROUND) < 4:
            self.go(AROUND)
        super().near(npc)

    def shop(self):
        return self.state["merchant"]

    def goods(self):
        return {o["id"]: o for o in self.shop()["offers"]}

    def counter(self):
        return {i["uid"]: i for i in self.shop()["counter"]["items"]}

    def purse(self):
        """O que uma recusa não pode mudar: tudo o que a lição já protege e a contagem de negociações."""
        return super().purse() + str(self.shop()["next"])

    def denies(self, code, kind, **fields):
        self.denied(code, kind, **{"quantity": 1, "request": self.shop()["next"], **fields})

    def buy(self, offer, quantity=1):
        spec, gold, had, number = GOODS[offer], int(self.hero()["gold"]), self.owned(), self.shop()["next"]
        events = [e for e in self.say("buy", offer=offer, quantity=quantity, request=number) if e["type"] == "itembought"]
        total = spec["buy"] * quantity
        check(len(events) == 1 and (events[0]["offer"], events[0]["quantity"], events[0]["price"], events[0]["total"]) == (offer, quantity, spec["buy"], total)
              and int(events[0]["gold"]) == int(self.hero()["gold"]) == gold - total, f"purchase of {offer}: {events}")
        check(self.owned().get(spec["item"], 0) == had.get(spec["item"], 0) + quantity and self.shop()["next"] == number + 1, f"goods of {offer}")
        self.denied("STALE_REQUEST", "buy", offer=offer, quantity=quantity, request=number)  # o mesmo pedido outra vez

    def sell(self, uid, quantity=1):
        shown, gold, had, number = self.counter()[uid], int(self.hero()["gold"]), self.owned(), self.shop()["next"]
        check(shown["price"] == PAID[shown["item"]] and shown["most"] >= quantity and shown["refusal"] == "", f"counter: {shown}")
        events = [e for e in self.say("sell", uid=uid, quantity=quantity, request=number) if e["type"] == "itemsold"]
        total = shown["price"] * quantity
        check(len(events) == 1 and (events[0]["uid"], events[0]["quantity"], events[0]["total"]) == (uid, quantity, total)
              and int(events[0]["gold"]) == int(self.hero()["gold"]) == gold + total, f"sale of {uid}: {events}")
        check(self.owned().get(shown["item"], 0) == had[shown["item"]] - quantity and self.shop()["next"] == number + 1, f"goods of {uid}")
        self.denied("STALE_REQUEST", "sell", uid=uid, quantity=quantity, request=number)

    def pile(self, item):
        return next(i["uid"] for i in self.hero()["inventory"]["items"] if i["item"] == item and i["slot"] is None)


def journey(dotnet):
    """Recusas por conversa, distância, Ouro, posse, equipado, missão e repetição; compras e vendas de uma e de várias unidades."""
    session, marks = Session(dotnet, SCENARIO), {}
    shown = session.shop()
    check((shown["next"], shown["limit"], shown["counter"]) == (1, 999, None)
          and [o["id"] for o in shown["offers"]] == [k for k, o in GOODS.items() if o["buy"]], f"offers: {shown}")
    check(all((o["refusal"], o["most"]) == ("NOT_ENOUGH_GOLD", 0) for o in shown["offers"]), f"refusals without gold: {shown}")
    for uid, slot in (("hero:1", "weapon"), ("hero:2", "armor")):
        session.gear("equip", uid=uid, slot=slot)
    session.denies("NO_CONVERSATION", "buy", offer="sell-tonic")
    session.near("tessa")
    session.denies("NO_CONVERSATION", "sell", uid="hero:3")
    session.say("talk", npc="tessa")
    counter = session.counter()
    check({u: i["refusal"] for u, i in counter.items()} == {"hero:1": "ITEM_IS_EQUIPPED", "hero:2": "ITEM_IS_EQUIPPED", "hero:3": ""}
          and counter["hero:3"]["most"] == 5, f"counter: {counter}")
    session.denies("NOT_ENOUGH_GOLD", "buy", offer="sell-tonic")
    session.denies("UNKNOWN_OFFER", "buy", offer="take-gel")
    session.denies("UNKNOWN_OFFER", "buy", offer="nothing")
    session.denies("ITEM_IS_EQUIPPED", "sell", uid="hero:1")
    session.denies("ITEM_NOT_IN_INVENTORY", "sell", uid="hero:99")
    session.denies("NOT_ENOUGH_ITEMS", "sell", uid="hero:3", quantity=6)
    session.denies("STALE_REQUEST", "sell", uid="hero:3", request=2)
    marks["refused"] = session.tick
    session.sell("hero:3")
    session.sell("hero:3", 2)
    check(session.counter()["hero:3"]["quantity"] == 2 and int(session.hero()["gold"]) == 3, "two sales")
    session.say("leave")
    check(session.shop()["counter"] is None, "the counter survived the talk")
    marks["sold"] = session.tick

    session.near("ilda")
    session.talk("ilda", "ask-first", "accept-first", "ok")
    session.near("bento")
    session.talk("bento", "report", "accept-slimes", "ok")
    session.say("talk", npc="bento")
    session.denies("UNKNOWN_OFFER", "buy", offer="sell-tonic")  # com Ouro bastante, mas a conversa é com outro
    session.denies("ITEM_NOT_ACCEPTED", "sell", uid=session.pile("tonic"))
    session.say("leave")
    session.near("tessa")
    session.say("talk", npc="tessa")
    most = session.goods()["sell-tonic"]["most"]
    check(most == int(session.hero()["gold"]) // GOODS["sell-tonic"]["buy"], f"most: {most}")
    session.denies("NOT_ENOUGH_GOLD", "buy", offer="sell-tonic", quantity=most + 1)
    session.buy("sell-tonic")
    session.buy("sell-tonic", most - 1)  # outra compra igual, de propósito: passa
    marks["bought"] = session.tick
    session.say("leave")

    # O gel que a missão em andamento pede não sai do inventário por venda.
    for _ in range(12):
        if session.quest("slime-trouble")["status"] == "ready":
            break
        check(session.until(lambda: session.entity("slime-a")["alive"], 900), "slime-a never came back")
        session.order("sword", "slime-a")
        check(session.until(lambda: not session.entity("slime-a")["alive"], 1800), "slime-a survived")
        session.step(act(0, "cancel"), ticks=1)
        for drop in [d["id"] for d in session.state["drops"] if d["item"] == "slime-gel"]:
            session.step(act(0, "fetch", drop=drop), ticks=1)
            session.until(lambda: not any(d["id"] == drop for d in session.state["drops"]), 300)
    check(session.quest("slime-trouble")["status"] == "ready", "the second quest is not ready")
    session.near("tessa")
    session.say("talk", npc="tessa")
    gel, spare = session.pile("slime-gel"), session.owned()["slime-gel"] - 4
    check(session.counter()[gel]["most"] == spare, f"spare gel: {session.counter()[gel]}")
    session.denies("QUEST_ITEM", "sell", uid=gel, quantity=spare + 1)
    if spare > 0:
        session.sell(gel, spare)
    check(session.quest("slime-trouble")["status"] == "ready", "the sale spoiled the quest")
    session.say("leave")
    session.near("ilda")
    session.talk("ilda", "deliver-gel", "ok")

    session.near("tessa")
    session.say("talk", npc="tessa")
    session.buy("sell-staff")
    staff = session.pile("training-staff")
    session.gear("equip", uid=staff, slot="weapon")
    session.denies("ITEM_IS_EQUIPPED", "sell", uid=staff)
    session.sell("hero:1")
    marks["staff"] = session.tick
    session.go((TESSA["x"] / M + 5, TESSA["y"] / M - 5))
    check(session.lore()["talk"] is None, "the talk survived the distance")
    session.denies("NO_CONVERSATION", "buy", offer="sell-tonic")
    session.close()
    print(f"merchant journey: {session.tick} ticks, {session.shop()['next'] - 1} deals, {session.hero()['gold']} gold left")
    return session, marks


def schema(dotnet):
    """Quantidade que não é um inteiro de 1 a 999 nem chega ao Core: o pedido é recusado e a sessão segue igual."""
    for quantity in (0, -1, 1.5, 1000, 2 ** 63, "1"):
        asked = {"op": "advance", "ticks": 1, "commands": [act(0, "buy", offer="sell-tonic", quantity=quantity, request=1)]}
        replies = [json.loads(line) if isinstance(line, (str, bytes)) else line for line in behaviour.run_host(dotnet, [STATE, asked, STATE], SCENARIO)]
        check(replies[1]["error"]["code"] == "SCHEMA" and replies[2]["state"] == replies[0]["state"], f"quantity {quantity}: {replies[1]}")


def determinism(dotnet, out, session):
    results, outcome = [], None
    for size in (1, 8, 8):
        outcome = behaviour.run_host(dotnet, [*flat.advances(session.script, session.tick, size), RESULT], SCENARIO)[-1]
        results.append(base.without_seq(outcome))
    check(results[0] == results[1] == results[2], "batches or processes diverged")
    document = flat.replay(dotnet, outcome, out, "merchant-run", SCENARIO)
    (out / "merchant-result.json").write_bytes(document)
    played = json.loads((out / "merchant-run-scenario.json").read_text(encoding="utf-8"))
    problems = contracts.check_field(played, json.loads(document))
    check(not problems, f"the independent replay disagrees: {problems[:1]}")


def saves(dotnet, out, session, marks):
    """Salvar depois das recusas, das vendas ou das compras: carregar dá o mesmo que seguir, com a mesma contagem."""
    for stale in out.glob("merchant-saves.db*"):
        stale.unlink()
    db = out / "merchant-saves.db"
    for label, mark in marks.items():
        head = flat.advances(session.script, mark, 1)
        tail = flat.advances(session.script, min(session.tick, mark + 120), 1, start=mark)
        whole = decoded(behaviour.run_host(dotnet, [*head, {"op": "save", "slot": label}, *tail, STATE], SCENARIO, db))
        check(whole[len(head)]["save"]["slot"] == label, f"{label}: no save: {whole[len(head)]}")
        resumed = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": label}, *tail, STATE], SCENARIO, db))
        check(resumed[0]["state"]["tick"] == mark and resumed[-1]["state"] == whole[-1]["state"], f"{label}: the resumed run diverged")


def migration(dotnet, out):
    """Um save com instrutora (0.13.0) ou da jornada (0.12.0) só entra por pedido explícito, com backup e tudo igual; quem estava no
    lugar da mercadora vai para o lado. No cenário antigo, o save antigo continua carregando."""
    for stale in out.glob("merchant-migration.db*"):
        stale.unlink()
    db = out / "merchant-migration.db"
    for slot, (scenario, validator) in OLDER.items():
        world.use(scenario, validator)
        old = vitality.Session(dotnet, scenario)
        for uid, place in (("hero:1", "weapon"), ("hero:2", "armor")):
            old.gear("equip", uid=uid, slot=place)
        old.near("ilda")
        old.talk("ilda", "ask-first", "accept-first", "ok")
        old.go(AROUND, (TESSA["x"] / M, TESSA["y"] / M))
        old.close()
        saved = decoded(behaviour.run_host(dotnet, [*flat.advances(old.script, old.tick, 8), {"op": "save", "slot": slot}, STATE], scenario, db))[-1]
        world.use(SCENARIO, VALIDATOR)
        before = rows(db)
        replies = decoded(behaviour.run_host(dotnet, [STATE, {"op": "load", "slot": slot}], SCENARIO, db))
        check(replies[1]["error"]["code"] == "SAVE_NEEDS_MIGRATION" and rows(db) == before, f"an old save was touched: {replies[1]}")
        ask = {"op": "migrate", "from": slot, "slot": f"merchant-{slot}"}
        moved = decoded(behaviour.run_host(dotnet, [ask, ask], SCENARIO, db))
        check(moved[0].get("save") == {"slot": ask["slot"], "revision": 1, "migratedFrom": slot}, f"migration {moved[0].get('error')}")
        check(moved[1]["error"]["code"] == "SAVE_CONFLICT", "a second migration must not overwrite")
        was, now = saved["state"], moved[0]["state"]
        for key in ("drops", "dropped", "ground"):
            check(was[key] == now[key], f"{key} changed")
        check(was["lore"]["quests"] == now["lore"]["quests"], "the journal changed")
        for a, b in zip(was["entities"], now["entities"]):
            bag = [{k: v for k, v in (e["inventory"] or {}).items() if k != "readyAt"} for e in (a, b)]  # o tempo recomeça em 0
            check(all(a[k] == b[k] for k in ("gold", "experience", "health", "energy", "abilities", "vitals")) and bag[0] == bag[1], f"{a['id']} changed")
        hero = next(e for e in now["entities"] if e["kind"] == "character")
        gap = max(abs(hero["x"] - TESSA["x"]), abs(hero["y"] - TESSA["y"])) / M
        check(now["merchant"]["next"] == 1 and 0.4 < gap < 2.0, f"next {now['merchant']['next']}, the hero is {gap:.2f} m from the merchant's place")
        check([r for r in rows(db) if r[0] == slot] == [r for r in before if r[0] == slot], "the original changed")
        world.use(scenario, validator)
        again = decoded(behaviour.run_host(dotnet, [{"op": "load", "slot": slot}, STATE], scenario, db))
        check(again[1]["state"] == saved["state"], "the old save no longer loads in its own scenario")
        print(f"merchant migration: {slot} save moved with backup, hero {gap:.2f} m from the merchant")
    check(len(list(out.glob("merchant-migration.db.pre-merchant*.bak"))) == len(OLDER), "backups")
    world.use(SCENARIO, VALIDATOR)


def held(dotnet, out):
    session, marks = journey(dotnet)
    schema(dotnet)
    determinism(dotnet, out, session)
    saves(dotnet, out, session, marks)


def main():
    """Sem partes nomeadas, todas, em ordem; nomeadas, só elas."""
    dotnet, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    parts = {"held": held, "migration": migration}
    for name in sys.argv[3:] or parts:
        world.use(SCENARIO, VALIDATOR)
        parts[name](dotnet, out)
    print("merchant: all checks passed")


if __name__ == "__main__":
    main()
