# Proveniência (LOTE053): script avulso que derivou os schemas 0.15.0 (cenário, resultado, cliente) e o save 0.14.0 dos
# 0.14.0/0.13.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import json


def load(name):
    return json.load(open(name, encoding="utf-8"))


def dump(name, document):
    open(name, "w", encoding="utf-8", newline="\n").write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")


def text(document):
    return json.dumps(document, ensure_ascii=False)


def whole(minimum, maximum):
    return {"type": "integer", "minimum": minimum, "maximum": maximum}


def strict(properties):
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties}


def array(items, minimum, maximum, unique=False):
    out = {"type": "array", "minItems": minimum, "maxItems": maximum, "items": items}
    if unique:
        out["uniqueItems"] = True
    return out


ID, UID, LONG = {"$ref": "#/$defs/id"}, {"$ref": "#/$defs/uid"}, 9223372036854775807
ROLES = array({"enum": ["dialogue", "quests", "trainer", "merchant"]}, 1, 4, unique=True)
MAX_PRICE, MAX_COUNT, MAX_OFFERS, MAX_TYPES, MAX_STACK = 1_000_000, 999, 64, 256, 9999
PRICE, COUNT, REQUEST = whole(1, MAX_PRICE), whole(1, MAX_COUNT), whole(1, LONG)
CODES = ["STALE_REQUEST", "ITEM_IS_EQUIPPED", "ITEM_BOUND", "QUEST_ITEM", "ITEM_NOT_ACCEPTED"]

# --- scenario 0.15.0
s = json.loads(text(load("scenario-0.14.schema.json")).replace("0.14.0", "0.15.0"))
s["title"] = ("rea.scenario 0.15.0 (EXPERIMENTAL, somente dados sintéticos; LOTE053): o 0.14.0 com o bloco merchant (preços e itens que não se "
              "vendem), a função merchant de um NPC e os comandos buy e sell. As versões anteriores são preservadas")
s["$defs"]["npc"]["properties"]["roles"] = ROLES
maybe = {"oneOf": [PRICE, {"type": "null"}]}
s["$defs"]["ware"] = strict({"id": ID, "npc": ID, "item": ID, "buy": maybe, "sell": maybe})
s["properties"]["merchant"] = strict({"id": ID, "version": {"const": "0.1.0"}, "offers": array({"$ref": "#/$defs/ware"}, 1, MAX_OFFERS),
                                      "locked": array(strict({"item": ID, "reason": {"enum": ["bound", "quest"]}}), 0, MAX_TYPES)})
s["properties"]["merchant"]["description"] = (
    "EXPERIMENTAL (LOTE053): por quanto Ouro o personagem compra (buy) e vende (sell) uma unidade a cada mercador, nulo quando não negocia, e os "
    "itens que nunca se vendem; valores sintéticos, estoque ilimitado e não guardado. O Core ainda exige ofertas de nome único, NPC com a "
    "função merchant, itens conhecidos, um item por mercador, algum preço em cada oferta, toda venda abaixo de toda compra do mesmo item e "
    "nenhum preço de venda para um item bloqueado.")
s["required"].append("merchant")
ORDER = {"tick": {"$ref": "#/$defs/tick"}, "type": None, "entity": ID}
s["$defs"]["buy"] = strict({**ORDER, "type": {"const": "buy"}, "offer": ID, "quantity": COUNT, "request": REQUEST})
s["$defs"]["sell"] = strict({**ORDER, "type": {"const": "sell"}, "uid": UID, "quantity": COUNT, "request": REQUEST})
for name in ("buy", "sell"):
    s["properties"]["commands"]["items"]["oneOf"].append({"$ref": f"#/$defs/{name}"})
dump("scenario-0.15.schema.json", s)

# --- result 0.15.0
r = json.loads(text(load("result-0.14.schema.json")).replace("0.14.0", "0.15.0"))
r["title"] = "rea.result 0.15.0 (EXPERIMENTAL; LOTE053): o 0.14.0 com trades no diário, os eventos item-bought e item-sold e as recusas dos mercadores"
journal = r["$defs"]["journal"]
journal["properties"]["trades"] = {"description": "LOTE053: negociações com mercadores já concluídas; o próximo pedido leva este número mais um.", **whole(0, LONG)}
journal["required"].append("trades")
DEAL = {"item": ID, "quantity": COUNT, "price": PRICE, "total": whole(1, MAX_PRICE * MAX_COUNT), "gold": r["$defs"]["entity"]["properties"]["gold"]}
for name, subject in (("item-bought", {"offer": ID}), ("item-sold", {"uid": UID})):
    fields = {"npc": ID, **subject, **DEAL}
    r["$defs"]["event"]["oneOf"].append({"additionalProperties": False, "required": list(fields),
                                         "properties": {"tick": True, "entity": True, "type": {"const": name}, **fields}})
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += CODES
dump("result-0.15.schema.json", r)

# --- save 0.14.0
v = text(load("save-0.13.schema.json"))
v = v.replace("urn:rea:contract:result:0.14.0", "urn:rea:contract:result:0.15.0").replace("urn:rea:contract:scenario:0.14.0", "urn:rea:contract:scenario:0.15.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.13.0", "urn:rea:contract:save:0.14.0"))
sv["properties"]["version"] = {"const": "0.14.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.13.0")
for name in ("buy", "sell"):
    sv["properties"]["commands"]["items"]["oneOf"].append({"$ref": f"urn:rea:contract:scenario:0.15.0#/$defs/{name}"})
sv["title"] = ("rea.save 0.14.0 (EXPERIMENTAL; LOTE053): sessão com mercadores; o diário guarda quantas negociações foram concluídas (trades) e o "
               "estoque, ilimitado, não é guardado. O 0.1.0 a 0.13.0 são preservados")
dump("save-0.14.schema.json", sv)

# --- client response 0.15.0
c = json.loads(text(load("client-response-0.14.schema.json")).replace("0.14.0", "0.15.0"))
c["title"] = "rea.client 0.15.0 (EXPERIMENTAL; LOTE053): o 0.14.0 com os preços dos mercadores, o máximo e o motivo de cada recusa, vindos do Core"
c["$defs"]["lore"]["properties"]["npcs"]["items"]["properties"]["roles"] = ROLES
MOST = whole(0, MAX_COUNT)
c["$defs"]["merchant"] = strict({
    "next": REQUEST, "limit": {"const": MAX_COUNT},
    "offers": array(strict({"id": ID, "npc": ID, "item": ID, "price": PRICE, "most": MOST,
                            "refusal": {"enum": ["", "NOT_ENOUGH_GOLD", "INVENTORY_FULL"]}}), 0, MAX_OFFERS),
    "counter": {"oneOf": [{"type": "null"}, strict({"npc": ID, "items": array(strict({
        "uid": UID, "item": ID, "quantity": whole(1, MAX_STACK), "price": whole(0, MAX_PRICE), "most": MOST,
        "refusal": {"enum": ["", "ITEM_IS_EQUIPPED", "ITEM_BOUND", "QUEST_ITEM", "ITEM_NOT_ACCEPTED", "GOLD_LIMIT"]}}), 0, 116)})]},
})
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["merchant"] = {"$ref": "#/$defs/merchant"}
state["required"].append("merchant")
ev = c["$defs"]["event"]
ev["properties"]["type"]["enum"] += ["itembought", "itemsold"]
ev["properties"].update({"price": PRICE, "total": whole(1, MAX_PRICE * MAX_COUNT)})
dump("client-response-0.15.schema.json", c)
print("ok")
