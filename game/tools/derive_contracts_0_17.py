# Proveniência (LOTE058-A): script avulso que derivou os schemas 0.17.0 (cenário, resultado, cliente) e o save 0.16.0 dos
# 0.16.0/0.15.0, que ficam como estão. Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
# Saídas: scenario-0.17, result-0.17, save-0.16 e client-response-0.17.
import json


def load(name):
    return json.load(open(name, encoding="utf-8"))


def dump(name, document):
    open(name, "w", encoding="utf-8", newline="\n").write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")


def text(document):
    return json.dumps(document, ensure_ascii=False)


# --- scenario 0.17.0
s = json.loads(text(load("scenario-0.16.schema.json")).replace("0.16.0", "0.17.0"))
s["title"] = ("rea.scenario 0.17.0 (EXPERIMENTAL, somente dados sintéticos; LOTE058-A): o 0.16.0 com os tetos próprios da viagem de "
              "longa distância. As versões anteriores são preservadas")
travel = s["properties"]["travel"]
travel["properties"]["range"]["maximum"] = 80_000_000
travel["properties"]["search"]["maximum"] = 8000
travel["description"] = (
    "EXPERIMENTAL (LOTE058-A): range é até que distância, em unidades, um destino é aceito; search, quantas células cada busca de rota "
    "pode abrir. Os tetos (80 m e 8.000 células) são limites experimentais para o cenário atual, não a solução de regiões maiores.")
dump("scenario-0.17.schema.json", s)

# --- result 0.17.0
r = json.loads(text(load("result-0.16.schema.json")).replace("0.16.0", "0.17.0"))
r["title"] = ("rea.result 0.17.0 (EXPERIMENTAL; LOTE058-A): o 0.16.0 com o fim de viagem exhausted e a recusa SEARCH_EXHAUSTED, "
              "distinta de NO_ROUTE")
ended = [e for e in r["$defs"]["event"]["oneOf"] if e["properties"]["type"].get("const") == "travel-ended"]
assert len(ended) == 1
ended[0]["properties"]["reason"]["enum"].append("exhausted")
r["$defs"]["rejected"]["properties"]["error"]["properties"]["code"]["enum"].append("SEARCH_EXHAUSTED")
dump("result-0.17.schema.json", r)

# --- save 0.16.0
v = text(load("save-0.15.schema.json"))
v = v.replace("urn:rea:contract:result:0.16.0", "urn:rea:contract:result:0.17.0").replace("urn:rea:contract:scenario:0.16.0", "urn:rea:contract:scenario:0.17.0")
sv = json.loads(v.replace("urn:rea:contract:save:0.15.0", "urn:rea:contract:save:0.16.0"))
sv["properties"]["version"] = {"const": "0.16.0"}
sv["properties"]["migratedFrom"]["oneOf"][1]["properties"]["version"]["enum"].append("0.15.0")
sv["title"] = ("rea.save 0.16.0 (EXPERIMENTAL; LOTE058-A): sessão com a viagem de longa distância; os campos do estado são os do 0.15.0. "
               "O 0.1.0 a 0.15.0 são preservados")
dump("save-0.16.schema.json", sv)

# --- client response 0.17.0
c = json.loads(text(load("client-response-0.16.schema.json")).replace("0.16.0", "0.17.0"))
c["title"] = ("rea.client 0.17.0 (EXPERIMENTAL; LOTE058-A): o 0.16.0 com a viagem suspensa que seria recusada por busca esgotada. "
              "rejected pode trazer ROUTE_BUDGET, que é do host e não do Core")
c["$defs"]["event"]["properties"]["problem"]["enum"].append("SEARCH_EXHAUSTED")
dump("client-response-0.17.schema.json", c)
print("ok")
