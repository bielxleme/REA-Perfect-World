# Proveniência (LOTE-048-B): script avulso que derivou os schemas 0.9.0 (cenário, resultado, cliente) e o save 0.8.0 dos
# 0.8.0/0.7.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import copy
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


def listed(items, maximum, minimum=0):
    return {"type": "array", **({"minItems": minimum} if minimum else {}), "maxItems": maximum, "items": items}


LONG = 9223372036854775807
ID, OPTIONAL = {"$ref": "#/$defs/id"}, {"$ref": "#/$defs/optionalId"}
DROP = {"description": "Identidade de um drop: drop:número.", "type": "string", "pattern": "^drop:[1-9][0-9]{0,17}(?![\\s\\S])"}
GOLD = {"description": "Saldo de Ouro, em texto como a experiência; nunca negativo nem acima de 999.999.999.999.", "type": "string",
        "pattern": "^(0|[1-9][0-9]{0,11})(?![\\s\\S])"}
AMOUNT, PILE, FLAG = whole(1, 1000000), whole(1, 9999), {"type": "boolean"}
COORDINATE, HEIGHT = whole(500000, 999500000), whole(-100000000, 1000000000000000)
GROUND = strict({"id": {"$ref": "#/$defs/drop"}, "source": ID, "item": OPTIONAL, "quantity": AMOUNT, "x": COORDINATE, "y": COORDINATE, "z": HEIGHT,
                 "until": whole(1, LONG)})
CODES = ["UNKNOWN_DROP", "DROP_UNREACHABLE", "NOTHING_TO_COLLECT", "GOLD_LIMIT"]


def commands(tick, entity, drop):
    kinds = (("collect", {"drop": drop}), ("collect-nearby", {}), ("auto-pickup", {"enabled": FLAG}))
    return [copy.deepcopy(strict({"tick": tick, "type": {"const": kind}, "entity": entity, **extra})) for kind, extra in kinds]


# --- scenario 0.9.0
s = json.loads(text(load("scenario-0.8.schema.json")).replace("0.8.0", "0.9.0"))
s["title"] = "rea.scenario 0.9.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-048-B): o 0.8.0 com tabelas de recompensa por criatura e comandos de coleta. As versões anteriores são preservadas"
s["$defs"]["drop"] = DROP
ENTRY = strict({"item": ID, "chance": {"description": "Em milésimos; 1000 é garantido.", **whole(1, 1000)}, "min": PILE,
                "max": {"description": "Não passa da pilha do item (o Core confere).", **PILE}})
TABLE = strict({"entity": ID, "gold": strict({"min": whole(0, 1000000), "max": whole(0, 1000000)}), "items": listed(ENTRY, 8)})
s["properties"]["loot"] = {
    "description": "EXPERIMENTAL (LOTE-048-B): tabelas de recompensa por criatura. lifetime: ticks que um drop dura; range: distância máxima de coleta. O "
                   "Core ainda exige criatura existente, uma tabela por criatura, item do catálogo, mínimo até o máximo e quantidade até a pilha.",
    **strict({"id": ID, "version": {"const": "0.1.0"}, "lifetime": whole(1, 27000), "range": whole(0, 10000000), "tables": listed(TABLE, 64)})}
s["required"].append("loot")
options = s["properties"]["commands"]["items"]["oneOf"]
for option in commands({"$ref": "#/$defs/tick"}, ID, {"$ref": "#/$defs/drop"}):
    name = option["properties"]["type"]["const"]
    s["$defs"][name] = option
    options.append({"$ref": f"#/$defs/{name}"})
dump("scenario-0.9.schema.json", s)

# --- result 0.9.0
r = json.loads(text(load("result-0.8.schema.json")).replace("0.8.0", "0.9.0"))
r["title"] = "rea.result 0.9.0 (EXPERIMENTAL; LOTE-048-B): o 0.8.0 com Ouro e coleta automática por entidade, os drops do chão e três eventos"
r["$defs"]["drop"] = DROP
r["$defs"]["ground"] = GROUND
entity = r["$defs"]["entity"]
entity["properties"].update(gold=GOLD, autoCollect=FLAG)
entity["required"] += ["gold", "autoCollect"]
ok = r["$defs"]["ok"]
ok["properties"].update(drops=listed({"$ref": "#/$defs/ground"}, 256), dropped=whole(0, LONG))
ok["required"] += ["drops", "dropped"]
NAMED = {"drop": {"$ref": "#/$defs/drop"}, "item": OPTIONAL, "quantity": AMOUNT}
events = r["$defs"]["event"]["oneOf"]
for kind, extra in (("dropped", {"x": COORDINATE, "y": COORDINATE, "z": HEIGHT, "until": whole(1, LONG)}), ("collected", {"gold": GOLD}), ("expired", {})):
    events.append({"additionalProperties": False, "required": [*NAMED, *extra], "properties": {"tick": True, "entity": True, "type": {"const": kind}, **NAMED, **extra}})
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += CODES
dump("result-0.9.schema.json", r)

# --- save 0.8.0
v = text(load("save-0.7.schema.json"))
v = v.replace("urn:rea:contract:result:0.8.0", "urn:rea:contract:result:0.9.0").replace("urn:rea:contract:scenario:0.8.0", "urn:rea:contract:scenario:0.9.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.7.0", "urn:rea:contract:save:0.8.0"))
sv["properties"]["version"] = {"const": "0.8.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.7.0")
sv["title"] = "rea.save 0.8.0 (EXPERIMENTAL; LOTE-048-B): sessão com drops, Ouro e coleta automática, em ticks do Core. O 0.1.0 a 0.7.0 são preservados"
state = sv["$defs"]["state"]
state["properties"].update(drops=listed({"$ref": "urn:rea:contract:result:0.9.0#/$defs/ground"}, 256), dropped=whole(0, LONG))
state["required"] += ["drops", "dropped"]
options = sv["properties"]["commands"]["items"]["oneOf"]
engage = next(o for o in options if o["properties"]["type"].get("const") == "attack")
options += commands(engage["properties"]["tick"], engage["properties"]["entity"], {"$ref": "urn:rea:contract:result:0.9.0#/$defs/drop"})
dump("save-0.8.schema.json", sv)

# --- client response 0.9.0
c = json.loads(text(load("client-response-0.8.schema.json")).replace("0.8.0", "0.9.0"))
c["title"] = "rea.client 0.9.0 (EXPERIMENTAL; LOTE-048-B): respostas do host para cenários com recompensas: drops, Ouro e coleta"
c["$defs"]["drop"] = DROP
c["$defs"]["ground"] = GROUND
entity = c["$defs"]["entity"]
entity["properties"].update(gold=GOLD, autoCollect=FLAG)
entity["required"] += ["gold", "autoCollect"]
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"].update(loot=strict({"lifetime": whole(1, 27000), "range": whole(0, 10000000)}), drops=listed({"$ref": "#/$defs/ground"}, 256),
                           dropped=whole(0, LONG))
state["required"] += ["drops", "dropped"]
event = c["$defs"]["event"]["properties"]
event["type"]["enum"] += ["dropped", "collected", "expired"]
event["quantity"] = whole(0, 1000000)
event["item"] = OPTIONAL
event["until"] = {"oneOf": [event["until"], whole(1, LONG)]}
for name, spec in (("drop", {"$ref": "#/$defs/drop"}), ("x", COORDINATE), ("y", COORDINATE), ("z", HEIGHT), ("gold", GOLD)):
    if name in event:
        event[name] = {"anyOf": [event[name], spec]}
    else:
        event[name] = spec
dump("client-response-0.9.schema.json", c)
print("ok")
