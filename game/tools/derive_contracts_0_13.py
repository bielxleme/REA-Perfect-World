# Proveniência (LOTE-050-A): script avulso que derivou os schemas 0.13.0 (cenário, resultado, cliente) e o save 0.12.0 dos
# 0.12.0/0.11.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import json

UNIT = 1_000_000
INT64 = 9223372036854775807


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


def recovering(node):
    """Todo modificador (buff ou debuff) passa a aceitar o valor recovery; nada mais muda."""
    if isinstance(node, dict):
        stat = node.get("properties", {}).get("stat")
        if stat == {"enum": ["attack", "defense"]}:
            node["properties"]["stat"] = {"enum": ["attack", "defense", "recovery"]}
        for value in node.values():
            recovering(value)
    elif isinstance(node, list):
        for value in node:
            recovering(value)


ID = {"$ref": "#/$defs/id"}

# --- scenario 0.13.0
s = json.loads(text(load("scenario-0.12.schema.json")).replace("0.12.0", "0.13.0"))
s["title"] = ("rea.scenario 0.13.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-050-A): o 0.12.0 com o bloco vitality (regeneração natural, "
              "retorno depois da derrota e pontos seguros) e o modificador recovery. As versões anteriores são preservadas")
recovering(s)
ability_props = {}
for key, value in s["$defs"]["ability"]["properties"].items():
    ability_props[key] = value
    if key == "radius":
        ability_props["approachSelectedTarget"] = {
            "description": "EXPERIMENTAL: a área nociva autocentrada usa a seleção somente como guia de aproximação; sem seleção, permanece local.",
            "type": "boolean",
        }
        ability_props["approachMargin"] = {
            "description": "EXPERIMENTAL: folga em unidades antes do alcance real, usada somente pela aproximação de uma área autocentrada híbrida contra alvo móvel.",
            **whole(0, 15 * UNIT),
        }
s["$defs"]["ability"]["properties"] = ability_props
s["$defs"]["haven"] = strict({"id": ID, "name": label(40), "x": whole(0, 1000 * UNIT), "y": whole(0, 1000 * UNIT), "heading": whole(0, 255),
                              "unlocked": {"type": "boolean"}})
s["properties"]["vitality"] = strict({
    "id": ID, "version": {"const": "0.1.0"},
    "regeneration": strict({"interval": whole(1, 3000), "life": whole(0, 10_000), "energy": whole(0, 10_000)}),
    "revival": strict({"delay": whole(0, 18_000), "life": whole(1, 1000)}),
    "havens": array({"$ref": "#/$defs/haven"}, 1, 16),
})
s["properties"]["vitality"]["description"] = ("EXPERIMENTAL (LOTE-050-A): regeneração a cada interval ticks, na mesma taxa em combate e fora dele; "
                                              "retorno delay ticks depois da queda, com life milésimos da vida máxima e a energia de antes. O Core "
                                              "ainda exige o bloco lore, ids únicos, ao menos um ponto desbloqueado e cada ponto dentro do mundo, "
                                              "fora de obstáculos e de NPCs.")
s["required"].append("vitality")
dump("scenario-0.13.schema.json", s)

# --- result 0.13.0
r = json.loads(text(load("result-0.12.schema.json")).replace("0.12.0", "0.13.0"))
r["title"] = "rea.result 0.13.0 (EXPERIMENTAL; LOTE-050-A): o 0.12.0 com o retorno de cada personagem e o evento revived"
r["$defs"]["vitals"] = strict({"revive": whole(0, INT64), "havens": array(ID, 1, 16, unique=True)})
entity = r["$defs"]["entity"]
entity["properties"]["vitals"] = {"description": "LOTE-050-A: nulo para criaturas; revive é 0 de pé ou antes de a volta ser marcada.",
                                  "oneOf": [{"$ref": "#/$defs/vitals"}, {"type": "null"}]}
entity["required"].append("vitals")


def event(kind, properties):
    return {"additionalProperties": False, "required": list(properties), "properties": {"tick": True, "entity": True, "type": {"const": kind}, **properties}}


r["$defs"]["event"]["oneOf"].append(event("revived", {"haven": ID, "health": whole(1, INT64)}))
dump("result-0.13.schema.json", r)

# --- save 0.12.0
v = text(load("save-0.11.schema.json"))
v = v.replace("urn:rea:contract:result:0.12.0", "urn:rea:contract:result:0.13.0").replace("urn:rea:contract:scenario:0.12.0", "urn:rea:contract:scenario:0.13.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.11.0", "urn:rea:contract:save:0.12.0"))
sv["properties"]["version"] = {"const": "0.12.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.11.0")
sv["title"] = ("rea.save 0.12.0 (EXPERIMENTAL; LOTE-050-A): sessão com regeneração e pontos seguros; o retorno vai em cada entidade. "
               "O 0.1.0 a 0.11.0 são preservados")
dump("save-0.12.schema.json", sv)

# --- client response 0.13.0
c = json.loads(text(load("client-response-0.12.schema.json")).replace("0.12.0", "0.13.0"))
c["title"] = "rea.client 0.13.0 (EXPERIMENTAL; LOTE-050-A): o 0.12.0 com o retorno de cada personagem, as taxas e os pontos seguros vindos do Core"
cid = {"$ref": "#/$defs/id"}
c["$defs"]["vitality"] = strict({
    "interval": whole(1, 3000), "life": whole(0, 10_000), "energy": whole(0, 10_000), "delay": whole(0, 18_000), "returnLife": whole(1, 1000),
    "havens": array(strict({"id": cid, "name": label(40), "x": whole(0, 1000 * UNIT), "y": whole(0, 1000 * UNIT),
                            "z": whole(-100_000_000, 1_000_000_000_000_000), "heading": whole(0, 255)}), 1, 16),
}, optional=("havens",))
centity = c["$defs"]["entity"]
centity["properties"]["vitals"] = {"oneOf": [strict({"revive": whole(0, INT64), "havens": array(cid, 1, 16, unique=True)}), {"type": "null"}]}
centity["required"].append("vitals")
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["vitality"] = {"$ref": "#/$defs/vitality"}
state["required"].append("vitality")
ev = c["$defs"]["event"]
ev["properties"]["type"]["enum"].append("revived")
ev["properties"]["haven"] = cid
dump("client-response-0.13.schema.json", c)
print("ok")
