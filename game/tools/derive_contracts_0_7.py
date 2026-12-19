# Proveniência (LOTE-047-B): script avulso que derivou os schemas 0.7.0 (cenário, resultado, cliente) e o save 0.6.0 dos
# 0.6.0/0.5.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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


def label(maximum):
    return {"type": "string", "maxLength": maximum, "pattern": "^[ -~¡-ſ]+$", "not": {"pattern": "[\\n\\r]"}}


LONG = 9223372036854775807
ID, OPTIONAL = {"$ref": "#/$defs/id"}, {"$ref": "#/$defs/optionalId"}
STAGES = ["windup", "impact", "miss", "cancelled"]
LASTING = ["buff", "debuff", "dot"]
PHASE, LONGEST, STACKS = whole(1, 300), whole(1, 27000), whole(1, 10)
EFFECTS = {"oneOf": [
    strict({"kind": {"enum": ["damage", "heal"]}, "power": whole(1, 1000000)}),
    strict({"kind": {"enum": ["buff", "debuff"]}, "stat": {"enum": ["attack", "defense"]}, "power": whole(1, 500), "duration": LONGEST, "stacks": STACKS}),
    strict({"kind": {"const": "dot"}, "power": whole(1, 1000000), "duration": LONGEST, "period": LONGEST, "stacks": STACKS})]}
ABILITY = {
    "description": "EXPERIMENTAL (LOTE-047-B): tempos em ticks, distâncias em unidades. cast 0 é instantânea; radius 0 é um alvo só. O Core ainda exige: "
                   "duration múltiplo de period, e id único. name, description, animation e visual são só da apresentação.",
    **strict({"id": ID, "name": label(40), "description": label(200), "level": whole(1, LONG), "learned": {"type": "boolean"}, "cost": whole(0, LONG),
              "cast": whole(0, 300), "recovery": PHASE, "cooldown": whole(0, 27000), "target": {"enum": ["enemy", "self"]},
              "range": whole(0, 30000000), "radius": whole(0, 15000000),
              "effects": {"type": "array", "minItems": 1, "maxItems": 4, "items": EFFECTS}, "animation": ID, "visual": ID}),
    "oneOf": [
        {"properties": {"target": {"const": "enemy"}, "range": {"minimum": 900000}}},
        {"properties": {"target": {"const": "self"}, "range": {"const": 0}},
         "anyOf": [{"properties": {"radius": {"minimum": 1}}},
                   {"properties": {"effects": {"items": {"properties": {"kind": {"enum": ["heal", "buff"]}}}}}}]}]}
LEARNED = {"description": "Habilidades que a entidade aprendeu, do catálogo abilities.", "type": "array", "maxItems": 16, "uniqueItems": True, "items": ID}
COOLDOWNS = {"type": "array", "maxItems": 64, "items": strict({"ability": ID, "until": whole(0, LONG)})}
ACTIVE = {"description": "Efeitos temporários em vigor: no máximo um por habilidade e índice. attack e next só no dano periódico.", "type": "array", "maxItems": 256,
          "items": strict({"ability": ID, "index": whole(0, 3), "source": ID, "stacks": STACKS, "attack": whole(0, LONG), "next": whole(0, LONG), "until": whole(0, LONG)})}


def gifted(entity):
    entity["properties"].update(abilities=copy.deepcopy(LEARNED), effects=copy.deepcopy(ACTIVE))
    entity["required"] += ["abilities", "effects"]
    fighter = entity["properties"]["fighter"]
    fighter["properties"].update(ability=OPTIONAL, cooldowns=COOLDOWNS)
    fighter["required"] += ["ability", "cooldowns"]
    order = fighter["properties"]["order"]["oneOf"][1]
    order["properties"].update(attack=OPTIONAL, ability=OPTIONAL)
    order["required"].append("ability")


def command(tick, entity):
    return {"type": "object", "additionalProperties": False, "required": ["tick", "type", "entity", "ability"],
            "properties": {"tick": tick, "type": {"const": "ability"}, "entity": entity, "ability": copy.deepcopy(entity)}}


# --- scenario 0.7.0
s = json.loads(text(load("scenario-0.6.schema.json")).replace("0.6.0", "0.7.0"))
s["title"] = "rea.scenario 0.7.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-047-B): o 0.6.0 com catálogo de habilidades, aprendizado e o comando ability. As versões anteriores são preservadas"
s["properties"]["abilities"] = strict({"id": ID, "version": {"const": "0.1.0"}, "entries": {"type": "array", "minItems": 1, "maxItems": 64, "items": {"$ref": "#/$defs/ability"}}})
s["required"].append("abilities")
s["$defs"]["ability"] = ABILITY
for kind in ("character", "creature"):
    s["$defs"][kind]["properties"]["abilities"] = LEARNED
    s["$defs"][kind]["required"].append("abilities")
s["$defs"]["invoke"] = command({"$ref": "#/$defs/tick"}, ID)
s["properties"]["commands"]["items"]["oneOf"].append({"$ref": "#/$defs/invoke"})
dump("scenario-0.7.schema.json", s)

# --- result 0.7.0
r = json.loads(text(load("result-0.6.schema.json")).replace("0.6.0", "0.7.0"))
r["title"] = "rea.result 0.7.0 (EXPERIMENTAL; LOTE-047-B): o 0.6.0 com aprendizado, recargas, efeitos temporários e os eventos ability, affected e faded"
gifted(r["$defs"]["entity"])
EVENT = {"tick": True, "entity": True}
r["$defs"]["event"]["oneOf"] += [
    {"additionalProperties": False, "required": ["target", "ability", "stage", "until", "reason"],
     "properties": {**EVENT, "type": {"const": "ability"}, "target": ID, "ability": ID, "stage": {"enum": STAGES}, "until": whole(0, LONG), "reason": OPTIONAL}},
    {"additionalProperties": False, "required": ["target", "ability", "index", "effect", "stacks", "until"],
     "properties": {**EVENT, "type": {"const": "affected"}, "target": ID, "ability": ID, "index": whole(0, 3), "effect": {"enum": LASTING}, "stacks": STACKS, "until": whole(0, LONG)}},
    {"additionalProperties": False, "required": ["ability", "index"],
     "properties": {**EVENT, "type": {"const": "faded"}, "ability": ID, "index": whole(0, 3)}}]
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += ["UNKNOWN_ABILITY", "ABILITY_NOT_KNOWN", "ON_COOLDOWN"]
dump("result-0.7.schema.json", r)

# --- save 0.6.0
v = text(load("save-0.5.schema.json"))
v = v.replace("urn:rea:contract:result:0.6.0", "urn:rea:contract:result:0.7.0").replace("urn:rea:contract:scenario:0.6.0", "urn:rea:contract:scenario:0.7.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.5.0", "urn:rea:contract:save:0.6.0"))
sv["properties"]["version"] = {"const": "0.6.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"] = {"enum": ["0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0"]}
sv["title"] = "rea.save 0.6.0 (EXPERIMENTAL; LOTE-047-B): sessão com habilidades: aprendizado, recargas, conjuração pendente e efeitos temporários. O 0.1.0 a 0.5.0 são preservados"
options = sv["properties"]["commands"]["items"]["oneOf"]
engage = next(o for o in options if o["properties"]["type"].get("const") == "attack")
options.append(command(copy.deepcopy(engage["properties"]["tick"]), copy.deepcopy(engage["properties"]["entity"])))
dump("save-0.6.schema.json", sv)

# --- client response 0.7.0
c = json.loads(text(load("client-response-0.6.schema.json")).replace("0.6.0", "0.7.0"))
c["title"] = "rea.client 0.7.0 (EXPERIMENTAL; LOTE-047-B): respostas do host para cenários com habilidades"
gifted(c["$defs"]["entity"])
c["$defs"]["snapshot"]["properties"]["state"]["properties"]["abilities"] = {"$ref": "urn:rea:contract:scenario:0.7.0#/properties/abilities/properties/entries"}
event = c["$defs"]["event"]["properties"]
event["type"]["enum"] += ["invoked", "affected", "faded"]
event.update(ability=ID, index=whole(0, 3), effect={"enum": LASTING}, stacks=STACKS)
dump("client-response-0.7.schema.json", c)
print("ok")
