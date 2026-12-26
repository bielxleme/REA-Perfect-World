# Proveniência (LOTE052): script avulso que derivou os schemas 0.14.0 (cenário, resultado, cliente) e o save 0.13.0 dos
# 0.13.0/0.12.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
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


def strict(properties, optional=()):
    return {"type": "object", "additionalProperties": False, "required": [k for k in properties if k not in optional], "properties": properties}


def array(items, minimum, maximum, unique=False):
    out = {"type": "array", "minItems": minimum, "maxItems": maximum, "items": items}
    if unique:
        out["uniqueItems"] = True
    return out


ID = {"$ref": "#/$defs/id"}
ROLES = array({"enum": ["dialogue", "quests", "trainer"]}, 1, 3, unique=True)
MAX_GOLD, MAX_COUNT, MAX_OFFERS, MAX_ITEMS, MAX_LEARNED = 1_000_000, 999, 64, 4, 16
CODES = ["UNKNOWN_OFFER", "ALREADY_LEARNED", "ABILITY_LIMIT", "NOT_ENOUGH_GOLD", "NOT_ENOUGH_ITEMS"]

# --- scenario 0.14.0
s = json.loads(text(load("scenario-0.13.schema.json")).replace("0.13.0", "0.14.0"))
s["title"] = ("rea.scenario 0.14.0 (EXPERIMENTAL, somente dados sintéticos; LOTE052): o 0.13.0 com o bloco trainer (ofertas de habilidades), a "
              "função trainer de um NPC, a consequência learn e o comando learn. As versões anteriores são preservadas")
s["$defs"]["npc"]["properties"]["roles"] = ROLES
option = s["$defs"]["dialogue"]["properties"]["nodes"]["items"]["properties"]["options"]["items"]["properties"]
condition = copy.deepcopy(option["when"]["items"])
option["then"]["items"] = {"oneOf": [option["then"]["items"], strict({"kind": {"const": "learn"}, "offer": ID})]}
s["$defs"]["offer"] = strict({"id": ID, "npc": ID, "ability": ID, "when": array(condition, 0, 4), "gold": whole(0, MAX_GOLD),
                              "items": array(strict({"item": ID, "quantity": whole(1, MAX_COUNT)}), 0, MAX_ITEMS)})
s["properties"]["trainer"] = strict({"id": ID, "version": {"const": "0.1.0"}, "offers": array({"$ref": "#/$defs/offer"}, 1, MAX_OFFERS)})
s["properties"]["trainer"]["description"] = ("EXPERIMENTAL (LOTE052): o que cada instrutor ensina, com requisitos (todos obrigatórios) e preço em Ouro e itens; "
                                             "valores sintéticos. O Core ainda exige ofertas de nome único, NPC com a função trainer, habilidade do catálogo "
                                             "que precise ser aprendida, itens conhecidos sem repetição e requisitos com o que existe.")
s["required"].append("trainer")
s["$defs"]["learn"] = strict({"tick": {"$ref": "#/$defs/tick"}, "type": {"const": "learn"}, "entity": ID, "offer": ID})
s["properties"]["commands"]["items"]["oneOf"].append({"$ref": "#/$defs/learn"})
dump("scenario-0.14.schema.json", s)

# --- result 0.14.0
r = json.loads(text(load("result-0.13.schema.json")).replace("0.13.0", "0.14.0"))
r["title"] = "rea.result 0.14.0 (EXPERIMENTAL; LOTE052): o 0.13.0 com o evento ability-learned e as recusas dos instrutores"
GOLD = r["$defs"]["entity"]["properties"]["gold"]
learned = {"npc": ID, "offer": ID, "ability": ID, "paid": whole(0, MAX_GOLD),
           "taken": array(strict({"item": ID, "quantity": whole(1, MAX_COUNT)}), 0, MAX_ITEMS), "gold": GOLD}
r["$defs"]["event"]["oneOf"].append({"additionalProperties": False, "required": list(learned),
                                     "properties": {"tick": True, "entity": True, "type": {"const": "ability-learned"}, **learned}})
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += CODES
dump("result-0.14.schema.json", r)

# --- save 0.13.0
v = text(load("save-0.12.schema.json"))
v = v.replace("urn:rea:contract:result:0.13.0", "urn:rea:contract:result:0.14.0").replace("urn:rea:contract:scenario:0.13.0", "urn:rea:contract:scenario:0.14.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.12.0", "urn:rea:contract:save:0.13.0"))
sv["properties"]["version"] = {"const": "0.13.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.12.0")
sv["properties"]["commands"]["items"]["oneOf"].append({"$ref": "urn:rea:contract:scenario:0.14.0#/$defs/learn"})
sv["title"] = ("rea.save 0.13.0 (EXPERIMENTAL; LOTE052): sessão com instrutores; o aprendido vai em abilities, na ordem em que foi aprendido. "
               "O 0.1.0 a 0.12.0 são preservados")
dump("save-0.13.schema.json", sv)

# --- client response 0.14.0
c = json.loads(text(load("client-response-0.13.schema.json")).replace("0.13.0", "0.14.0"))
c["title"] = "rea.client 0.14.0 (EXPERIMENTAL; LOTE052): o 0.13.0 com as ofertas dos instrutores e o motivo de cada recusa, vindos do Core"
c["$defs"]["lore"]["properties"]["npcs"]["items"]["properties"]["roles"] = ROLES
c["$defs"]["trainer"] = strict({
    "limit": {"const": MAX_LEARNED},
    "offers": array(strict({
        "id": ID, "npc": ID, "ability": ID, "level": whole(1, 9223372036854775807), "gold": whole(0, MAX_GOLD),
        "items": array(strict({"item": ID, "quantity": whole(1, MAX_COUNT), "held": whole(0, 999_900)}), 0, MAX_ITEMS),
        "refusal": {"enum": ["", "ALREADY_LEARNED", "LEVEL_TOO_LOW", "CONDITION_NOT_MET", "ABILITY_LIMIT", "NOT_ENOUGH_GOLD", "NOT_ENOUGH_ITEMS"]},
    }), 1, MAX_OFFERS),
})
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["trainer"] = {"$ref": "#/$defs/trainer"}
state["required"].append("trainer")
ev = c["$defs"]["event"]
ev["properties"]["type"]["enum"].append("abilitylearned")
ev["properties"].update({"offer": ID, "paid": whole(0, MAX_GOLD)})
dump("client-response-0.14.schema.json", c)
print("ok")
