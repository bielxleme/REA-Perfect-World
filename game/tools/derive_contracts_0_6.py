# Proveniência (LOTE-047-A): script avulso que derivou os schemas 0.6.0 (cenário, resultado, cliente) e o save 0.5.0 dos
# 0.5.0/0.4.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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
FAR = 1000000000
ID, OPTIONAL = {"$ref": "#/$defs/id"}, {"$ref": "#/$defs/optionalId"}
STAGES = ["windup", "impact", "miss", "cancelled"]
ATTACK = {"description": "EXPERIMENTAL (LOTE-047-A): fases e intervalo em ticks, alcance centro a centro em unidades; interval não é menor que windup + recovery. Sem potência: o dano é o do ataque básico.",
          **strict({"id": ID, "style": {"enum": ["melee", "ranged"]}, "windup": whole(1, 300), "recovery": whole(1, 300),
                    "interval": whole(2, 3000), "range": whole(900000, 30000000)})}
KNOWN = {"description": "Ataques da entidade, do catálogo attacks; a criatura usa o primeiro.", "type": "array", "minItems": 1, "maxItems": 8, "uniqueItems": True, "items": ID}
ORDER = strict({"attack": ID, "target": ID, "life": whole(0, LONG), "wayX": whole(-1, FAR), "wayY": whole(-1, FAR), "lastX": whole(0, FAR),
                "lastY": whole(0, FAR), "stalls": whole(0, 2147483647)})
FIGHTER = {"description": "Estado de combate do LOTE-047-A: life conta os ressurgimentos; until é o tick do impacto ou do fim da recuperação.",
           **strict({"life": whole(0, LONG), "stage": {"enum": ["none", "windup", "recovery"]}, "attack": OPTIONAL, "target": OPTIONAL,
                     "targetLife": whole(0, LONG), "until": whole(0, LONG), "order": {"oneOf": [{"type": "null"}, ORDER]}})}


def with_fighter(entity):
    entity["properties"]["fighter"] = copy.deepcopy(FIGHTER)
    entity["required"].append("fighter")


def command(tick, entity, attack):
    return {"type": "object", "additionalProperties": False, "required": ["tick", "type", "entity", "attack"],
            "properties": {"tick": tick, "type": {"const": "attack"}, "entity": entity, "attack": attack}}


# --- scenario 0.6.0: "attack" passa a dizer o perfil e "cancel" é novo
s = json.loads(text(load("scenario-0.5.schema.json")).replace("0.5.0", "0.6.0"))
s["title"] = "rea.scenario 0.6.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-047-A): o 0.5.0 com perfis de ataque, ordem de ataque e cancelamento. As versões anteriores são preservadas"
s["properties"]["attacks"] = {"type": "array", "minItems": 1, "maxItems": 64, "items": {"$ref": "#/$defs/attack"}}
s["required"].append("attacks")
s["$defs"]["attack"] = ATTACK
for kind in ("character", "creature"):
    s["$defs"][kind]["properties"]["attacks"] = KNOWN
    s["$defs"][kind]["required"].append("attacks")
s["$defs"]["entityOnly"]["properties"]["type"]["enum"] = ["stop", "wander", "target-nearest", "cancel"]
s["$defs"]["engage"] = command({"$ref": "#/$defs/tick"}, ID, ID)
s["properties"]["commands"]["items"]["oneOf"].append({"$ref": "#/$defs/engage"})
dump("scenario-0.6.schema.json", s)

# --- result 0.6.0
r = json.loads(text(load("result-0.5.schema.json")).replace("0.5.0", "0.6.0"))
r["title"] = "rea.result 0.6.0 (EXPERIMENTAL; LOTE-047-A): o 0.5.0 com o estado de combate e os eventos swung e disengaged"
with_fighter(r["$defs"]["entity"])
EVENT = {"tick": True, "entity": True}
r["$defs"]["event"]["oneOf"] += [
    {"additionalProperties": False, "required": ["target", "attack", "stage", "until", "reason"],
     "properties": {**EVENT, "type": {"const": "swung"}, "target": ID, "attack": ID, "stage": {"enum": STAGES}, "until": whole(0, LONG), "reason": OPTIONAL}},
    {"additionalProperties": False, "required": ["target", "reason"],
     "properties": {**EVENT, "type": {"const": "disengaged"}, "target": ID, "reason": ID}}]
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += ["UNKNOWN_ATTACK", "ATTACK_NOT_KNOWN", "NO_LINE_OF_SIGHT"]
dump("result-0.6.schema.json", r)

# --- save 0.5.0
v = text(load("save-0.4.schema.json"))
v = v.replace("urn:rea:contract:result:0.5.0", "urn:rea:contract:result:0.6.0").replace("urn:rea:contract:scenario:0.5.0", "urn:rea:contract:scenario:0.6.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.4.0", "urn:rea:contract:save:0.5.0"))
sv["properties"]["version"] = {"const": "0.5.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"] = {"enum": ["0.1.0", "0.2.0", "0.3.0", "0.4.0"]}
sv["title"] = "rea.save 0.5.0 (EXPERIMENTAL; LOTE-047-A): sessão com ciclo de ataque, inclusive um golpe em andamento. O 0.1.0 a 0.4.0 são preservados"
options = sv["properties"]["commands"]["items"]["oneOf"]
only = next(o for o in options if "attack" in o["properties"]["type"].get("enum", []))
only["properties"]["type"]["enum"] = ["stop", "wander", "target-nearest", "cancel"]
options.append(command(copy.deepcopy(only["properties"]["tick"]), copy.deepcopy(only["properties"]["entity"]), copy.deepcopy(only["properties"]["entity"])))
dump("save-0.5.schema.json", sv)

# --- client response 0.6.0
c = json.loads(text(load("client-response-0.5.schema.json")).replace("0.5.0", "0.6.0"))
c["title"] = "rea.client 0.6.0 (EXPERIMENTAL; LOTE-047-A): respostas do host para cenários com ciclo de ataque"
with_fighter(c["$defs"]["entity"])
c["$defs"]["entity"]["properties"]["attacks"] = {"type": "array", "minItems": 1, "maxItems": 8, "items": ID}
c["$defs"]["entity"]["required"].append("attacks")
c["$defs"]["snapshot"]["properties"]["state"]["properties"]["attacks"] = {"$ref": "urn:rea:contract:scenario:0.6.0#/properties/attacks"}
event = c["$defs"]["event"]["properties"]
event["type"]["enum"] += ["swung", "disengaged"]
event.update(attack=ID, stage={"enum": STAGES}, until={"$ref": "#/$defs/natural"}, reason=OPTIONAL)
dump("client-response-0.6.schema.json", c)
print("ok")
