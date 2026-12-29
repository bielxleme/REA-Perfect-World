# Proveniência (LOTE060-A): script avulso que derivou os schemas 0.18.0 (cenário, resultado, cliente) e o save 0.17.0 dos
# 0.17.0/0.16.0, que ficam como estão. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
# Saídas: scenario-0.18, result-0.18, save-0.17 e client-response-0.18.
import json


def load(name):
    return json.load(open(name, encoding="utf-8"))


def dump(name, document):
    open(name, "w", encoding="utf-8", newline="\n").write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")


def text(document):
    return json.dumps(document, ensure_ascii=False)


def closed(properties, **extra):
    """Objeto fechado: todas as propriedades são obrigatórias."""
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties, **extra}


def number(minimum, maximum):
    return {"type": "integer", "minimum": minimum, "maximum": maximum}


ID, LIMIT = {"$ref": "#/$defs/id"}, 9223372036854775807
PILE = closed({"item": ID, "quantity": number(1, 999)})

# --- scenario 0.18.0
s = json.loads(text(load("scenario-0.17.schema.json")).replace("0.17.0", "0.18.0"))
s["title"] = ("rea.scenario 0.18.0 (EXPERIMENTAL, somente dados sintéticos; LOTE060-A): o 0.17.0 com o bloco crafting, a função crafter e o "
              "comando craft. As versões anteriores são preservadas")
s["required"].append("crafting")
s["$defs"]["npc"]["properties"]["roles"]["items"]["enum"].append("crafter")
s["$defs"]["npc"]["properties"]["roles"]["maxItems"] = 5
s["$defs"]["recipe"] = closed({
    "id": ID, "npc": ID, "when": s["$defs"]["offer"]["properties"]["when"],
    "inputs": {"type": "array", "minItems": 1, "maxItems": 4, "items": PILE},
    "output": PILE})
s["properties"]["crafting"] = closed(
    {"id": ID, "version": {"const": "0.1.0"}, "recipes": {"type": "array", "minItems": 1, "maxItems": 64, "items": {"$ref": "#/$defs/recipe"}}},
    description=("EXPERIMENTAL (LOTE060-A): receitas de fabricação manual, instantânea e sem taxa em Ouro. O Core ainda exige nomes únicos, "
                 "NPC com a função crafter, itens conhecidos e não bloqueados, produto que caiba numa pilha, nenhuma volta entre receitas e "
                 "nenhuma receita que transforme só Ouro em mais Ouro."))
s["$defs"]["craft"] = closed({"tick": {"$ref": "#/$defs/tick"}, "type": {"const": "craft"}, "entity": ID, "recipe": ID, "request": number(1, LIMIT)})
s["properties"]["commands"]["items"]["oneOf"].append({"$ref": "#/$defs/craft"})
dump("scenario-0.18.schema.json", s)

# --- result 0.18.0
r = json.loads(text(load("result-0.17.schema.json")).replace("0.17.0", "0.18.0"))
r["title"] = "rea.result 0.18.0 (EXPERIMENTAL; LOTE060-A): o 0.17.0 com crafts no diário, o evento item-crafted e a recusa UNKNOWN_RECIPE"
journal = r["$defs"]["journal"]
journal["required"].append("crafts")
journal["properties"]["crafts"] = {"description": "LOTE060-A: fabricações já concluídas; o próximo pedido leva este número mais um.",
                                   **number(0, LIMIT)}
events = r["$defs"]["event"]["oneOf"]
sold = [e for e in events if e["properties"]["type"].get("const") == "item-sold"]
assert len(sold) == 1
events.append({"additionalProperties": False, "required": ["npc", "recipe", "taken", "item", "quantity"], "properties": {
    "tick": True, "entity": True, "type": {"const": "item-crafted"}, "npc": ID, "recipe": ID,
    "taken": {"type": "array", "minItems": 1, "maxItems": 4, "items": PILE}, "item": ID, "quantity": number(1, 999)}})
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"].append("UNKNOWN_RECIPE")
dump("result-0.18.schema.json", r)

# --- save 0.17.0
v = text(load("save-0.16.schema.json"))
v = v.replace("urn:rea:contract:result:0.17.0", "urn:rea:contract:result:0.18.0").replace("urn:rea:contract:scenario:0.17.0", "urn:rea:contract:scenario:0.18.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.16.0", "urn:rea:contract:save:0.17.0"))
sv["properties"]["version"] = {"const": "0.17.0"}
sv["properties"]["commands"]["items"]["oneOf"].append({"$ref": "urn:rea:contract:scenario:0.18.0#/$defs/craft"})
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"] = {"const": "0.16.0"}
sv["title"] = ("rea.save 0.17.0 (EXPERIMENTAL; LOTE060-A): sessão com a fabricação; o estado é o do 0.16.0 com crafts no diário. "
               "O 0.1.0 a 0.16.0 são preservados")
dump("save-0.17.schema.json", sv)

# --- client response 0.18.0
c = json.loads(text(load("client-response-0.17.schema.json")).replace("0.17.0", "0.18.0"))
c["title"] = "rea.client 0.18.0 (EXPERIMENTAL; LOTE060-A): o 0.17.0 com as receitas no estado (crafting) e o evento itemcrafted"
c["$defs"]["lore"]["properties"]["npcs"]["items"]["properties"]["roles"]["items"]["enum"].append("crafter")
event = c["$defs"]["event"]["properties"]
event["type"]["enum"].append("itemcrafted")
event["recipe"] = ID
count = number(0, 999900)  # até 100 espaços de 9999
c["$defs"]["crafting"] = closed({
    "next": number(1, LIMIT),
    "recipes": {"type": "array", "minItems": 1, "maxItems": 64, "items": closed({
        "id": ID, "npc": ID,
        "inputs": {"type": "array", "minItems": 1, "maxItems": 4, "items": closed(
            {"item": ID, "quantity": number(1, 999), "held": count, "reserved": number(0, 255744)})},  # 64 missões × 4 objetivos × 999
        "output": PILE,
        "refusal": {"enum": ["", "LEVEL_TOO_LOW", "CONDITION_NOT_MET", "NOT_ENOUGH_ITEMS", "QUEST_ITEM", "INVENTORY_FULL"]}})}})
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["crafting"] = {"$ref": "#/$defs/crafting"}
state["required"].append("crafting")
dump("client-response-0.18.schema.json", c)
print("ok")
