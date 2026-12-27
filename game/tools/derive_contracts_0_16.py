# Proveniência (LOTE055-A): script avulso que derivou os schemas 0.16.0 (cenário, resultado, cliente) e o save 0.15.0 dos
# 0.15.0/0.14.0. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
# Saídas: scenario-0.16, result-0.16, save-0.15 e client-response-0.16.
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


ID, LONG = {"$ref": "#/$defs/id"}, 9223372036854775807
SPOT = whole(0, 1_000_000_000)          # o destino pedido: o Core recusa o que está fora do mundo
PLACE = whole(500_000, 999_500_000)     # um destino aceito está dentro do mundo
WAY, LAST = whole(-1, 1_000_000_000), whole(-1, 1_000_000_000)
CODES = ["DESTINATION_BLOCKED", "NO_ROUTE", "NOTHING_TO_RESUME"]
ENDS = ["arrived", "cancelled", "unreachable"]
TRAVEL = {
    "description": "LOTE055-A: a ida até um ponto. way: próximo ponto da rota; last e stalls detectam travamento (-1 = nenhum ou sem "
                   "medida); held: veio de um carregamento e espera resume-travel.",
    "oneOf": [{"type": "null"}, strict({"x": PLACE, "y": PLACE, "wayX": WAY, "wayY": WAY, "lastX": LAST, "lastY": LAST,
                                        "stalls": whole(0, 2147483647), "held": {"type": "boolean"}})],
}


def travelling(fighter):
    fighter["properties"]["travel"] = TRAVEL
    fighter["required"].append("travel")


# --- scenario 0.16.0
s = json.loads(text(load("scenario-0.15.schema.json")).replace("0.15.0", "0.16.0"))
s["title"] = ("rea.scenario 0.16.0 (EXPERIMENTAL, somente dados sintéticos; LOTE055-A): o 0.15.0 com o bloco travel (limites da viagem) e os "
              "comandos move-to e resume-travel. As versões anteriores são preservadas")
s["properties"]["travel"] = strict({"id": ID, "version": {"const": "0.1.0"}, "range": whole(1_000_000, 30_000_000), "search": whole(64, 4000)})
s["properties"]["travel"]["description"] = (
    "EXPERIMENTAL (LOTE055-A): range é até que distância, em unidades, um destino é aceito; search, quantas células cada busca de rota "
    "pode abrir. Os tetos (30 m e 4.000 células) são limites experimentais, sujeitos a validação.")
s["required"].append("travel")
ORDER = {"tick": {"$ref": "#/$defs/tick"}, "type": None, "entity": ID}
s["$defs"]["move-to"] = strict({**ORDER, "type": {"const": "move-to"}, "x": SPOT, "y": SPOT})
s["$defs"]["resume-travel"] = strict({**ORDER, "type": {"const": "resume-travel"}})
for name in ("move-to", "resume-travel"):
    s["properties"]["commands"]["items"]["oneOf"].append({"$ref": f"#/$defs/{name}"})
dump("scenario-0.16.schema.json", s)

# --- result 0.16.0
r = json.loads(text(load("result-0.15.schema.json")).replace("0.15.0", "0.16.0"))
r["title"] = "rea.result 0.16.0 (EXPERIMENTAL; LOTE055-A): o 0.15.0 com travel no combate de cada entidade, os eventos travel-started e travel-ended e as recusas da viagem"
travelling(r["$defs"]["entity"]["properties"]["fighter"])
for name, extra in (("travel-started", {}), ("travel-ended", {"reason": {"enum": ENDS}})):
    fields = {"x": PLACE, "y": PLACE, **extra}
    r["$defs"]["event"]["oneOf"].append({"additionalProperties": False, "required": list(fields),
                                         "properties": {"tick": True, "entity": True, "type": {"const": name}, **fields}})
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"] += CODES
dump("result-0.16.schema.json", r)

# --- save 0.15.0
v = text(load("save-0.14.schema.json"))
v = v.replace("urn:rea:contract:result:0.15.0", "urn:rea:contract:result:0.16.0").replace("urn:rea:contract:scenario:0.15.0", "urn:rea:contract:scenario:0.16.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.14.0", "urn:rea:contract:save:0.15.0"))
sv["properties"]["version"] = {"const": "0.15.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.14.0")
for name in ("move-to", "resume-travel"):
    sv["properties"]["commands"]["items"]["oneOf"].append({"$ref": f"urn:rea:contract:scenario:0.16.0#/$defs/{name}"})
sv["title"] = ("rea.save 0.15.0 (EXPERIMENTAL; LOTE055-A): sessão com a viagem até um ponto, em andamento ou suspensa à espera de "
               "confirmação. O 0.1.0 a 0.14.0 são preservados")
dump("save-0.15.schema.json", sv)

# --- client response 0.16.0
c = json.loads(text(load("client-response-0.15.schema.json")).replace("0.15.0", "0.16.0"))
c["title"] = "rea.client 0.16.0 (EXPERIMENTAL; LOTE055-A): o 0.15.0 com a viagem de cada personagem e os eventos travelstarted, travelended e travelheld"
travelling(c["$defs"]["entity"]["properties"]["fighter"])
ev = c["$defs"]["event"]
ev["properties"]["type"]["enum"] += ["travelstarted", "travelended", "travelheld"]
ev["properties"]["problem"] = {"description": "LOTE055-A: por que a viagem suspensa seria recusada agora; nulo: pode retomar.",
                               "enum": [None, "DESTINATION_BLOCKED", "OUT_OF_RANGE", "NO_ROUTE"]}
dump("client-response-0.16.schema.json", c)
print("ok")
