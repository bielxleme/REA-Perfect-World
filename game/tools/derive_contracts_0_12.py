# Proveniência (LOTE-049-A): script avulso que derivou os schemas 0.12.0 (cenário, resultado, cliente) e o save 0.11.0 dos
# 0.11.0/0.10.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import json

UNIT = 1_000_000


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


def label(maximum):
    return {"type": "string", "maxLength": maximum, "pattern": "^[ -~¡-ſ]+$", "not": {"pattern": "[\\n\\r]"}}


def array(items, minimum, maximum, unique=False):
    out = {"type": "array", "minItems": minimum, "maxItems": maximum, "items": items}
    if unique:
        out["uniqueItems"] = True
    return out


ID = {"$ref": "#/$defs/id"}
STATUSES = ["locked", "available", "active", "ready", "pending", "done"]
CODES = ["UNKNOWN_NPC", "NO_CONVERSATION", "UNKNOWN_OPTION", "CONDITION_NOT_MET", "UNKNOWN_QUEST", "QUEST_UNAVAILABLE", "QUEST_NOT_ACTIVE",
         "QUEST_INCOMPLETE", "NO_PENDING_REWARD"]
PILE = strict({"item": ID, "quantity": whole(1, 9999)})

# --- scenario 0.12.0
s = json.loads(text(load("scenario-0.11.schema.json")).replace("0.11.0", "0.12.0"))
s["title"] = ("rea.scenario 0.12.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-049-A): o 0.11.0 com o bloco lore (NPCs, diálogos e "
              "missões) e os comandos talk, choose, leave, abandon e claim. As versões anteriores são preservadas")
condition = {"oneOf": [
    strict({"kind": {"const": "level"}, "min": whole(1, 9223372036854775807)}),
    strict({"kind": {"const": "quest"}, "quest": ID, "is": array({"enum": STATUSES}, 1, len(STATUSES), unique=True)}),
    strict({"kind": {"const": "item"}, "item": ID, "min": whole(1, 999)}),
]}
option = strict({"id": ID, "text": label(240), "when": array(condition, 0, 4),
                 "then": array(strict({"kind": {"enum": ["accept", "deliver", "claim"]}, "quest": ID}), 0, 3),
                 "next": {"oneOf": [ID, {"type": "null"}]}})
s["$defs"]["npc"] = strict({"id": ID, "name": label(40), "roles": array({"enum": ["dialogue", "quests"]}, 1, 2, unique=True),
                            "x": whole(0, 1000 * UNIT), "y": whole(0, 1000 * UNIT), "heading": whole(0, 255), "dialogue": ID, "visual": ID})
s["$defs"]["dialogue"] = strict({"id": ID, "nodes": array(strict({"id": ID, "text": label(240), "options": array(option, 1, 6)}), 1, 32)})
s["$defs"]["quest"] = strict({
    "id": ID, "name": label(40), "summary": label(240), "giver": ID, "receiver": ID, "level": whole(1, 9223372036854775807),
    "requires": array(ID, 0, 4, unique=True),
    "objectives": array(strict({"kind": {"enum": ["defeat", "collect", "interact"]}, "text": label(80), "targets": array(ID, 1, 8, unique=True),
                                "count": whole(1, 999)}), 1, 4),
    "reward": strict({"experience": whole(0, 1_000_000_000), "gold": whole(0, 1_000_000), "items": array(PILE, 0, 4)}),
})
s["properties"]["lore"] = strict({"id": ID, "version": {"const": "0.1.0"}, "range": whole(1, 10 * UNIT),
                                  "npcs": array({"$ref": "#/$defs/npc"}, 1, 32), "dialogues": array({"$ref": "#/$defs/dialogue"}, 1, 64),
                                  "quests": array({"$ref": "#/$defs/quest"}, 0, 64)})
s["properties"]["lore"]["description"] = ("EXPERIMENTAL (LOTE-049-A): NPCs, diálogos e missões, só dados. O Core ainda exige nomes únicos e "
                                          "distintos das entidades, NPC dentro do mundo e fora de obstáculos e corpos, alcance de 4 raios a 10 m, "
                                          "ligações conhecidas, quem aceita ser quem oferece e quem entrega ser quem recebe, requisitos declarados "
                                          "antes e recompensa dentro da pilha.")
s["required"].append("lore")
TICK = {"$ref": "#/$defs/tick"}
for name, field in (("talk", "npc"), ("choose", "option"), ("abandon", "quest"), ("claim", "quest")):
    s["$defs"][name] = strict({"tick": TICK, "type": {"const": name}, "entity": ID, field: ID})
s["$defs"]["leave"] = strict({"tick": TICK, "type": {"const": "leave"}, "entity": ID})
s["properties"]["commands"]["items"]["oneOf"] += [{"$ref": f"#/$defs/{name}"} for name in ("talk", "choose", "leave", "abandon", "claim")]
dump("scenario-0.12.schema.json", s)

# --- result 0.12.0
r = json.loads(text(load("result-0.11.schema.json")).replace("0.11.0", "0.12.0"))
r["title"] = "rea.result 0.12.0 (EXPERIMENTAL; LOTE-049-A): o 0.11.0 com o diário de cada personagem e os eventos de conversa e missão"
journal = strict({"quests": array(strict({"id": ID, "status": {"enum": ["active", "pending", "done"]}, "progress": array(whole(0, 999), 1, 4)}), 0, 64),
                  "talk": {"oneOf": [strict({"npc": ID, "node": ID}), {"type": "null"}]}})
r["$defs"]["journal"] = journal
entity = r["$defs"]["entity"]
entity["properties"]["journal"] = {"description": "LOTE-049-A: nulo para criaturas.", "oneOf": [{"$ref": "#/$defs/journal"}, {"type": "null"}]}
entity["required"].append("journal")
GOLD = r["$defs"]["entity"]["properties"]["gold"]
piles = array(PILE, 0, 4)


def event(kind, properties):
    return {"additionalProperties": False, "required": list(properties), "properties": {"tick": True, "entity": True, "type": {"const": kind}, **properties}}


r["$defs"]["event"]["oneOf"] += [
    event("talked", {"npc": ID, "node": ID}),
    event("chose", {"npc": ID, "node": ID, "option": ID}),
    event("talk-ended", {"npc": ID, "reason": {"enum": ["closed", "left", "away", "defeated"]}}),
    event("quest-accepted", {"quest": ID}),
    event("quest-progressed", {"quest": ID, "objective": whole(0, 3), "value": whole(1, 999)}),
    event("quest-delivered", {"quest": ID, "npc": ID, "taken": piles}),
    event("quest-rewarded", {"quest": ID, "experience": {"$ref": "#/$defs/natural"}, "earned": whole(0, 1_000_000), "items": piles, "gold": GOLD}),
    event("reward-withheld", {"quest": ID, "reason": {"enum": ["full", "limit"]}}),
    event("quest-abandoned", {"quest": ID}),
]
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += CODES
dump("result-0.12.schema.json", r)

# --- save 0.11.0
v = text(load("save-0.10.schema.json"))
v = v.replace("urn:rea:contract:result:0.11.0", "urn:rea:contract:result:0.12.0").replace("urn:rea:contract:scenario:0.11.0", "urn:rea:contract:scenario:0.12.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.10.0", "urn:rea:contract:save:0.11.0"))
sv["properties"]["version"] = {"const": "0.11.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.10.0")
sv["properties"]["commands"]["items"]["oneOf"] += [{"$ref": f"urn:rea:contract:scenario:0.12.0#/$defs/{name}"}
                                                   for name in ("talk", "choose", "leave", "abandon", "claim")]
sv["title"] = "rea.save 0.11.0 (EXPERIMENTAL; LOTE-049-A): sessão com NPCs, diálogos e missões; o diário vai em cada entidade. O 0.1.0 a 0.10.0 são preservados"
dump("save-0.11.schema.json", sv)

# --- client response 0.12.0
c = json.loads(text(load("client-response-0.11.schema.json")).replace("0.11.0", "0.12.0"))
c["title"] = "rea.client 0.12.0 (EXPERIMENTAL; LOTE-049-A): o 0.11.0 com NPCs, sinais, conversa aberta e registro de missões vindos do Core"
cid = {"$ref": "#/$defs/id"}
reward = strict({"experience": {"$ref": "#/$defs/natural"}, "gold": whole(0, 1_000_000), "items": array(strict({"item": cid, "quantity": whole(1, 9999)}), 0, 4)})
c["$defs"]["lore"] = strict({
    "range": whole(1, 10 * UNIT),
    "npcs": array(strict({"id": cid, "name": label(40), "roles": array({"enum": ["dialogue", "quests"]}, 1, 2, unique=True), "x": whole(0, 1000 * UNIT),
                          "y": whole(0, 1000 * UNIT), "z": whole(-100_000_000, 1_000_000_000_000_000), "heading": whole(0, 255), "visual": cid}), 1, 32),
    "viewer": cid,
    "markers": {"type": "object", "maxProperties": 32, "propertyNames": cid,
                "additionalProperties": strict({"marker": {"enum": ["", "available", "active", "ready"]}, "near": {"type": "boolean"}})},
    "talk": {"oneOf": [strict({"npc": cid, "name": label(40), "node": cid, "text": label(240),
                               "options": array(strict({"id": cid, "text": label(240), "ends": {"type": "boolean"}}), 0, 6)}), {"type": "null"}]},
    "quests": array(strict({"id": cid, "name": label(40), "summary": label(240), "status": {"enum": STATUSES[1:]}, "giver": label(40), "receiver": label(40),
                            "objectives": array(strict({"kind": {"enum": ["defeat", "collect", "interact"]}, "text": label(80), "current": whole(0, 999),
                                                        "count": whole(1, 999)}), 1, 4),
                            "reward": reward}), 0, 64),
}, optional=("npcs",))
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["lore"] = {"$ref": "#/$defs/lore"}
state["required"].append("lore")
ev = c["$defs"]["event"]
ev["properties"]["type"]["enum"] += ["talked", "chose", "talkended", "questaccepted", "questprogressed", "questdelivered", "questrewarded",
                                     "rewardwithheld", "questabandoned"]
ev["properties"].update({"npc": cid, "node": cid, "option": cid, "quest": cid, "objective": whole(0, 3), "value": whole(1, 999),
                         "taken": array(strict({"item": cid, "quantity": whole(1, 9999)}), 0, 4),
                         "items": array(strict({"item": cid, "quantity": whole(1, 9999)}), 0, 4),
                         "experience": {"$ref": "#/$defs/natural"}, "earned": whole(0, 1_000_000)})
dump("client-response-0.12.schema.json", c)
print("ok")
