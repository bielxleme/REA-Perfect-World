# Proveniência (LOTE-048-A): script avulso que derivou os schemas 0.8.0 (cenário, resultado, cliente) e o save 0.7.0 dos
# 0.7.0/0.6.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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
NULLABLE = {"oneOf": [ID, {"type": "null"}]}
UID = {"description": "Identidade de uma instância de item: entidade:número.", "type": "string", "pattern": "^[a-z][a-z0-9-]{0,31}:[1-9][0-9]{0,17}(?![\\s\\S])"}
QUANTITY, CAPACITY, SPACE = whole(1, 9999), whole(0, 100), whole(0, 99)
STATS = ["strength", "vitality", "agility", "intellect"]

s = json.loads(text(load("scenario-0.7.schema.json")).replace("0.7.0", "0.8.0"))
ABILITY = s["$defs"]["ability"]["properties"]
LABEL40, LABEL200 = ABILITY["name"], ABILITY["description"]
BUFF = copy.deepcopy(next(e for e in ABILITY["effects"]["items"]["oneOf"] if "stat" in e["properties"]))
BUFF["properties"]["kind"] = {"const": "buff"}
EFFECTS = {"oneOf": [strict({"kind": {"const": "heal"}, "power": whole(1, 1000000)}), BUFF,
                     strict({"kind": {"enum": ["health", "energy"]}, "amount": whole(1, 1000000)})]}
WORN = ["weapon", "armor", "accessory"]
NOTHING = {"maxProperties": 0}
ITEM = {
    "description": "EXPERIMENTAL (LOTE-048-A): definição de item. fits é o tipo de lugar em que se equipa; attack é o perfil de ataque que uma arma poderá "
                   "usar (nenhuma regra o lê ainda). O Core ainda exige id único, também entre as habilidades, e um lugar que aceite fits. name, description, "
                   "subcategory e visual são só da apresentação.",
    **strict({"id": ID, "name": LABEL40, "description": LABEL200, "category": {"enum": [*WORN, "consumable", "material"]}, "subcategory": ID,
              "level": whole(1, LONG), "fits": NULLABLE, "stack": QUANTITY,
              "bonus": {"type": "object", "additionalProperties": False, "properties": {name: whole(0, LONG) for name in ("attack", "defense", *STATS)}},
              "effects": listed(EFFECTS, 4), "attack": NULLABLE, "visual": ID}),
    "oneOf": [
        {"properties": {"category": {"const": "weapon"}, "fits": ID, "stack": {"const": 1}, "effects": {"maxItems": 0}}},
        {"properties": {"category": {"enum": ["armor", "accessory"]}, "fits": ID, "stack": {"const": 1}, "effects": {"maxItems": 0}, "attack": {"type": "null"}}},
        {"properties": {"category": {"const": "consumable"}, "fits": {"type": "null"}, "bonus": NOTHING, "effects": {"minItems": 1}, "attack": {"type": "null"}}},
        {"properties": {"category": {"const": "material"}, "fits": {"type": "null"}, "bonus": NOTHING, "effects": {"maxItems": 0}, "attack": {"type": "null"}}}]}
PIECES = {**strict({"uid": {"$ref": "#/$defs/uid"}, "item": ID, "quantity": QUANTITY, "slot": OPTIONAL, "space": {"oneOf": [SPACE, {"type": "null"}]}}),
          "oneOf": [{"properties": {"slot": {"type": "null"}, "space": {"type": "integer"}}}, {"properties": {"slot": {"type": "string"}, "space": {"type": "null"}}}]}
STOCK = {"description": "Instâncias da entidade: guardadas (space) ou equipadas (slot), uma coisa ou outra. minted é o último número usado em uid.",
         **strict({"capacity": CAPACITY, "minted": whole(0, 999999999999999999), "readyAt": whole(0, LONG), "items": listed(PIECES, 116)})}


def commands(tick, entity, uid):
    kinds = (("equip", {"uid": uid, "slot": entity}), ("unequip", {"slot": entity}), ("use", {"uid": uid}), ("move-item", {"uid": uid, "space": SPACE}),
             ("split-item", {"uid": uid, "quantity": QUANTITY, "space": SPACE}))
    return [copy.deepcopy(strict({"tick": tick, "type": {"const": kind}, "entity": entity, **extra})) for kind, extra in kinds]


# --- scenario 0.8.0
s["title"] = "rea.scenario 0.8.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-048-A): o 0.7.0 com catálogo de itens versionado, inventário por espaços e comandos por instância. As versões anteriores são preservadas"
s["$defs"]["uid"] = UID
s["$defs"]["item"] = ITEM
s["properties"]["items"] = strict({"id": ID, "version": {"const": "0.1.0"},
                                   "interval": {"description": "Ticks entre dois usos ou trocas de equipamento.", **whole(0, 3000)},
                                   "slots": listed(strict({"id": ID, "name": LABEL40, "accepts": ID}), 16, 1), "entries": listed({"$ref": "#/$defs/item"}, 256, 1)})
for kind in ("character", "creature"):
    s["$defs"][kind]["properties"]["inventory"] = {"description": "Pilhas iniciais: cada uma ocupa o espaço seguinte.",
                                                   **strict({"capacity": CAPACITY, "items": listed(strict({"item": ID, "quantity": QUANTITY}), 100)})}
options = s["properties"]["commands"]["items"]["oneOf"]
options[:] = [o for o in options if o["$ref"] not in ("#/$defs/itemCommand", "#/$defs/unequip")]
del s["$defs"]["itemCommand"], s["$defs"]["unequip"]
for option in commands({"$ref": "#/$defs/tick"}, ID, {"$ref": "#/$defs/uid"}):
    name = option["properties"]["type"]["const"]
    s["$defs"][name] = option
    options.append({"$ref": f"#/$defs/{name}"})
dump("scenario-0.8.schema.json", s)

# --- result 0.8.0
r = json.loads(text(load("result-0.7.schema.json")).replace("0.7.0", "0.8.0"))
r["title"] = "rea.result 0.8.0 (EXPERIMENTAL; LOTE-048-A): o 0.7.0 com as instâncias de item no lugar de equipment e da lista inventory, e seis eventos item-*"
r["$defs"]["uid"] = UID
entity = r["$defs"]["entity"]
del entity["properties"]["equipment"]
entity["required"].remove("equipment")
entity["properties"]["inventory"] = STOCK
EVENT = {"tick": True, "entity": True}
PIECE = {"uid": {"$ref": "#/$defs/uid"}, "item": ID}
AMOUNT = {"$ref": "#/$defs/int64natural"}
events = r["$defs"]["event"]["oneOf"]
events[:] = [e for e in events if not {"used", "equipped"} & {e["properties"]["type"].get("const"), *e["properties"]["type"].get("enum", [])}]
for kind, extra in (("equipped", {"slot": ID}), ("unequipped", {"slot": ID, "space": SPACE}), ("used", {"quantity": whole(0, 9998), "health": AMOUNT, "energy": AMOUNT}),
                    ("moved", {"space": SPACE}), ("merged", {"into": {"$ref": "#/$defs/uid"}, "quantity": QUANTITY}),
                    ("divided", {"from": {"$ref": "#/$defs/uid"}, "quantity": QUANTITY, "space": SPACE})):
    events.append({"additionalProperties": False, "required": [*PIECE, *extra], "properties": {**EVENT, "type": {"const": f"item-{kind}"}, **PIECE, **extra}})
r["$defs"].pop("slot", None)
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += ["INVALID_QUANTITY", "INVALID_SPACE", "SPACE_OCCUPIED", "STACK_FULL", "NOT_CONSUMABLE", "NO_EFFECT"]
dump("result-0.8.schema.json", r)

# --- save 0.7.0
v = text(load("save-0.6.schema.json"))
v = v.replace("urn:rea:contract:result:0.7.0", "urn:rea:contract:result:0.8.0").replace("urn:rea:contract:scenario:0.7.0", "urn:rea:contract:scenario:0.8.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.6.0", "urn:rea:contract:save:0.7.0"))
sv["properties"]["version"] = {"const": "0.7.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"] = {"enum": ["0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0", "0.6.0"]}
sv["title"] = "rea.save 0.7.0 (EXPERIMENTAL; LOTE-048-A): sessão com itens por instância: identidade, quantidade, lugar e equipamento. O 0.1.0 a 0.6.0 são preservados"
options = sv["properties"]["commands"]["items"]["oneOf"]
options[:] = [o for o in options if not {"equip", "unequip"} & {o["properties"]["type"].get("const"), *o["properties"]["type"].get("enum", [])}]
engage = next(o for o in options if o["properties"]["type"].get("const") == "attack")
options += commands(engage["properties"]["tick"], engage["properties"]["entity"], {"$ref": "urn:rea:contract:result:0.8.0#/$defs/uid"})
dump("save-0.7.schema.json", sv)

# --- client response 0.8.0
c = json.loads(text(load("client-response-0.7.schema.json")).replace("0.7.0", "0.8.0"))
c["title"] = "rea.client 0.8.0 (EXPERIMENTAL; LOTE-048-A): respostas do host para cenários com itens por instância, com os valores derivados da entidade"
c["$defs"]["uid"] = UID
entity = c["$defs"]["entity"]
for name in WORN:
    del entity["properties"][name]
    entity["required"].remove(name)
NATURAL = {"$ref": "#/$defs/natural"}
entity["properties"].update(inventory=STOCK, attack=NATURAL, defense=NATURAL, base=strict({n: NATURAL for n in STATS}), attributes=strict({n: NATURAL for n in STATS}))
entity["required"] += ["attack", "defense", "base", "attributes"]
c["$defs"]["snapshot"]["properties"]["state"]["properties"]["items"] = {"$ref": "urn:rea:contract:scenario:0.8.0#/properties/items"}
event = c["$defs"]["event"]["properties"]
event["type"]["enum"] = [t for t in event["type"]["enum"] if t not in ("equipped", "unequipped", "used")] \
    + ["itemequipped", "itemunequipped", "itemused", "itemmoved", "itemmerged", "itemdivided"]
event.update(uid={"$ref": "#/$defs/uid"}, slot=ID, space=SPACE, quantity=whole(0, 9999), into={"$ref": "#/$defs/uid"}, health=whole(0, LONG), energy=whole(0, LONG))
event["from"] = {"$ref": "#/$defs/uid"}
dump("client-response-0.8.schema.json", c)
print("ok")
