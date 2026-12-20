# Proveniência (LOTE-048-B-R1): script avulso que derivou os schemas 0.10.0 (cenário, resultado, cliente) e o save 0.9.0 dos
# 0.9.0/0.8.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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


LONG = 9223372036854775807
PLACE = 1000000000
FETCH = {"description": "LOTE-048-B-R1: a ida até um drop. way: próximo ponto da rota (-1 = nenhum); last e stalls detectam travamento.",
         "oneOf": [{"type": "null"}, strict({"drop": {"$ref": "#/$defs/drop"}, "wayX": whole(-1, PLACE), "wayY": whole(-1, PLACE),
                                             "lastX": whole(0, PLACE), "lastY": whole(0, PLACE), "stalls": whole(0, 2147483647)})]}


def fetching(entity):
    fighter = entity["properties"]["fighter"]
    fighter["properties"]["fetch"] = copy.deepcopy(FETCH)
    fighter["required"].append("fetch")


def command(tick, entity, drop):
    return strict({"tick": tick, "type": {"const": "fetch"}, "entity": entity, "drop": drop})


# --- scenario 0.10.0
s = json.loads(text(load("scenario-0.9.schema.json")).replace("0.9.0", "0.10.0"))
s["title"] = "rea.scenario 0.10.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-048-B-R1): o 0.9.0 com drops sem prazo (lifetime 0), prazo por criatura e o comando fetch. As versões anteriores são preservadas"
loot = s["properties"]["loot"]
loot["description"] += " LOTE-048-B-R1: lifetime 0 é sem prazo; uma tabela pode ter o próprio prazo."
loot["properties"]["lifetime"] = whole(0, 27000)
loot["properties"]["tables"]["items"]["properties"]["lifetime"] = whole(0, 27000)
s["$defs"]["fetch"] = command({"$ref": "#/$defs/tick"}, {"$ref": "#/$defs/id"}, {"$ref": "#/$defs/drop"})
s["properties"]["commands"]["items"]["oneOf"].append({"$ref": "#/$defs/fetch"})
dump("scenario-0.10.schema.json", s)

# --- result 0.10.0
r = json.loads(text(load("result-0.9.schema.json")).replace("0.9.0", "0.10.0"))
r["title"] = "rea.result 0.10.0 (EXPERIMENTAL; LOTE-048-B-R1): o 0.9.0 com a ida até um drop, drops sem prazo (until 0) e os eventos released e withheld"
fetching(r["$defs"]["entity"])
r["$defs"]["ground"]["properties"]["until"] = whole(0, LONG)
NAMED = {"drop": {"$ref": "#/$defs/drop"}, "item": {"$ref": "#/$defs/optionalId"}, "quantity": whole(1, 1000000)}
events = r["$defs"]["event"]["oneOf"]
for event in events:
    if event["properties"].get("type", {}).get("const") == "dropped":
        event["properties"]["until"] = whole(0, LONG)
for kind, extra in (("released", {"drop": NAMED["drop"], "reason": {"enum": ["gone", "unreachable", "full", "limit", "cancelled"]}}),
                    ("withheld", {"item": NAMED["item"], "quantity": NAMED["quantity"]})):
    events.append({"additionalProperties": False, "required": list(extra), "properties": {"tick": True, "entity": True, "type": {"const": kind}, **extra}})
dump("result-0.10.schema.json", r)

# --- save 0.9.0
v = text(load("save-0.8.schema.json"))
v = v.replace("urn:rea:contract:result:0.9.0", "urn:rea:contract:result:0.10.0").replace("urn:rea:contract:scenario:0.9.0", "urn:rea:contract:scenario:0.10.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.8.0", "urn:rea:contract:save:0.9.0"))
sv["properties"]["version"] = {"const": "0.9.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.8.0")
sv["title"] = "rea.save 0.9.0 (EXPERIMENTAL; LOTE-048-B-R1): sessão com drops sem prazo e a ida até um drop, em ticks do Core. O 0.1.0 a 0.8.0 são preservados"
options = sv["properties"]["commands"]["items"]["oneOf"]
engage = next(o for o in options if o["properties"]["type"].get("const") == "attack")
options.append(command(copy.deepcopy(engage["properties"]["tick"]), copy.deepcopy(engage["properties"]["entity"]),
                       {"$ref": "urn:rea:contract:result:0.10.0#/$defs/drop"}))
dump("save-0.9.schema.json", sv)

# --- client response 0.10.0
c = json.loads(text(load("client-response-0.9.schema.json")).replace("0.9.0", "0.10.0"))
c["title"] = "rea.client 0.10.0 (EXPERIMENTAL; LOTE-048-B-R1): respostas do host para cenários com drops sem prazo e ida até um drop"
fetching(c["$defs"]["entity"])
c["$defs"]["ground"]["properties"]["until"] = whole(0, LONG)
c["$defs"]["snapshot"]["properties"]["state"]["properties"]["loot"]["properties"]["lifetime"] = whole(0, 27000)
event = c["$defs"]["event"]["properties"]
event["type"]["enum"] += ["released", "withheld"]
event["until"]["oneOf"][1] = whole(0, LONG)
dump("client-response-0.10.schema.json", c)
print("ok")
