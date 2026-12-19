# Proveniência (LOTE-046-C): script avulso que derivou os schemas 0.5.0 (cenário, resultado, cliente) e o save 0.4.0 dos
# 0.4.0/0.3.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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


LONG = 9223372036854775807
FAR = 2000000000
BEHAVIOR = {
    "description": "EXPERIMENTAL (LOTE-046-C): só criaturas. Alcances centro a centro, em unidades; respawn em ticks (0 = não ressurge); patrol não passa de leash.",
    "type": "object", "additionalProperties": False, "required": ["profile", "perception", "attackRange", "patrol", "leash", "respawn"],
    "properties": {"profile": {"enum": ["passive", "reactive", "aggressive"]}, "perception": whole(0, 30000000),
                   "attackRange": whole(900000, 10000000), "patrol": whole(0, 60000000), "leash": whole(0, 60000000), "respawn": whole(0, 27000)}}
MODES = ["idle", "patrol", "chase", "attack", "return", "defeated", "respawn"]
FIELDS = {"profile": {"enum": ["passive", "reactive", "aggressive"]}, "mode": {"enum": MODES}, "until": whole(0, LONG),
          "goalX": whole(-FAR, FAR), "goalY": whole(-FAR, FAR), "wayX": whole(-FAR, FAR), "wayY": whole(-FAR, FAR),
          "seen": whole(0, LONG), "calm": whole(0, LONG), "lastX": whole(0, FAR), "lastY": whole(0, FAR), "stalls": whole(0, 2147483647)}
MIND = {"description": "Estado comportamental do LOTE-046-C; nulo para quem não tem comportamento.",
        "oneOf": [{"type": "null"}, {"type": "object", "additionalProperties": False, "required": list(FIELDS), "properties": FIELDS}]}


def with_mind(entity):
    entity["properties"]["mind"] = copy.deepcopy(MIND)
    entity["required"].append("mind")


# --- scenario 0.5.0
s = json.loads(text(load("scenario-0.4.schema.json")).replace("0.4.0", "0.5.0"))
s["title"] = "rea.scenario 0.5.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-046-C): o 0.4.0 com o comportamento opcional de cada criatura. As versões anteriores são preservadas"
s["$defs"]["creature"]["properties"]["behavior"] = BEHAVIOR
dump("scenario-0.5.schema.json", s)

# --- result 0.5.0
r = json.loads(text(load("result-0.4.schema.json")).replace("0.4.0", "0.5.0"))
r["title"] = "rea.result 0.5.0 (EXPERIMENTAL; LOTE-046-C): o 0.4.0 com o estado comportamental e o evento respawned"
with_mind(r["$defs"]["entity"])
r["$defs"]["event"]["oneOf"].append({"additionalProperties": False, "properties": {"tick": True, "entity": True, "type": {"const": "respawned"}}})
dump("result-0.5.schema.json", r)

# --- save 0.4.0
v = text(load("save-0.3.schema.json"))
v = v.replace("urn:rea:contract:result:0.4.0", "urn:rea:contract:result:0.5.0").replace("urn:rea:contract:scenario:0.4.0", "urn:rea:contract:scenario:0.5.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.3.0", "urn:rea:contract:save:0.4.0"))
sv["properties"]["version"] = {"const": "0.4.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"] = {"enum": ["0.1.0", "0.2.0", "0.3.0"]}
sv["title"] = "rea.save 0.4.0 (EXPERIMENTAL; LOTE-046-C): sessão com comportamento de criaturas. O 0.1.0 a 0.3.0 são preservados"
dump("save-0.4.schema.json", sv)

# --- client response 0.5.0
c = json.loads(text(load("client-response-0.4.schema.json")).replace("0.4.0", "0.5.0"))
c["title"] = "rea.client 0.5.0 (EXPERIMENTAL; LOTE-046-C): respostas do host para cenários com comportamento"
with_mind(c["$defs"]["entity"])
c["$defs"]["event"]["properties"]["type"]["enum"].append("respawned")
dump("client-response-0.5.schema.json", c)
print("ok")
