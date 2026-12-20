# Proveniência (LOTE-048-B-R2): script avulso que derivou os schemas 0.11.0 (cenário, resultado, cliente) e o save 0.10.0 dos
# 0.10.0/0.9.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import json

CAPACITY = 10000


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


# --- scenario 0.11.0
s = json.loads(text(load("scenario-0.10.schema.json")).replace("0.10.0", "0.11.0"))
s["title"] = "rea.scenario 0.11.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-048-B-R2): o 0.10.0 com loot.capacity, o teto do chão persistente. As versões anteriores são preservadas"
loot = s["properties"]["loot"]
loot["description"] += " LOTE-048-B-R2: capacity é o teto de drops no chão; sem espaço reservado, a criatura espera para ressurgir."
loot["properties"]["capacity"] = whole(1, CAPACITY)
loot["required"].append("capacity")
dump("scenario-0.11.schema.json", s)

# --- result 0.11.0
r = json.loads(text(load("result-0.10.schema.json")).replace("0.10.0", "0.11.0"))
r["title"] = "rea.result 0.11.0 (EXPERIMENTAL; LOTE-048-B-R2): o 0.10.0 com o chão persistente, até 10.000 drops"
r["$defs"]["ok"]["properties"]["drops"]["maxItems"] = CAPACITY
dump("result-0.11.schema.json", r)

# --- save 0.10.0
v = text(load("save-0.9.schema.json"))
v = v.replace("urn:rea:contract:result:0.10.0", "urn:rea:contract:result:0.11.0").replace("urn:rea:contract:scenario:0.10.0", "urn:rea:contract:scenario:0.11.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.9.0", "urn:rea:contract:save:0.10.0"))
sv["properties"]["version"] = {"const": "0.10.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.9.0")
sv["title"] = "rea.save 0.10.0 (EXPERIMENTAL; LOTE-048-B-R2): sessão com o chão persistente. O 0.1.0 a 0.9.0 são preservados"
sv["$defs"]["state"]["properties"]["drops"]["maxItems"] = CAPACITY
dump("save-0.10.schema.json", sv)

# --- client response 0.11.0
c = json.loads(text(load("client-response-0.10.schema.json")).replace("0.10.0", "0.11.0"))
c["title"] = "rea.client 0.11.0 (EXPERIMENTAL; LOTE-048-B-R2): o 0.10.0 com os drops próximos e os totais do chão"
state = c["$defs"]["snapshot"]["properties"]["state"]
state["properties"]["ground"] = strict({"total": whole(0, CAPACITY), "capacity": whole(1, CAPACITY), "held": whole(0, 256)})
state["required"].append("ground")
dump("client-response-0.11.schema.json", c)
print("ok")
