# Proveniência (LOTE-045-B): script avulso que derivou os schemas 0.4.0/0.3.0 dos 0.3.0/0.2.0.
# Rodado uma vez, a partir de game/contracts; não faz parte da CI. Os schemas gerados é que valem.
import json, copy
def load(n): return json.load(open(n, encoding='utf-8'))
def dump(n, d): open(n, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, indent=2, ensure_ascii=False) + '\n')
def text(d): return json.dumps(d, ensure_ascii=False)

JUMP = {"type":"object","additionalProperties":False,"required":["tick","type","entity"],
        "properties":{"tick":{"type":"integer","minimum":0,"maximum":9223372036854775807},"type":{"const":"jump"},"entity":{"$ref":"#/$defs/id"}}}
TERRAIN = {
 "description":"LOTE-045-B (EXPERIMENTAL), rea.terrain 0.1.0: geometria sem apresentação. Vale a mais alta das superfícies em cada ponto.",
 "type":"object","additionalProperties":False,"required":["id","version","base","surfaces"],
 "properties":{"id":{"$ref":"#/$defs/id"},"version":{"const":"0.1.0"},
  "base":{"description":"Altura-base do mundo, em unidades.","type":"integer","minimum":-100000000,"maximum":100000000},
  "surfaces":{"type":"array","maxItems":256,"items":{"type":"object","additionalProperties":False,
   "required":["x0","y0","x1","y1","axis","h0","h1"],
   "properties":{"x0":{"type":"integer","minimum":0,"maximum":1000000000},"y0":{"type":"integer","minimum":0,"maximum":1000000000},
    "x1":{"type":"integer","minimum":0,"maximum":1000000000},"y1":{"type":"integer","minimum":0,"maximum":1000000000},
    "axis":{"description":"none = plana; x ou y = altura linear de h0 (no início) a h1 (no fim) ao longo do eixo.","enum":["none","x","y"]},
    "h0":{"type":"integer","minimum":-100000000,"maximum":100000000},"h1":{"type":"integer","minimum":-100000000,"maximum":100000000}}}}}}
PHYSICS = {
 "description":"EXPERIMENTAL: gravidade em unidades/tick², velocidades em unidades/tick, alturas e meia-largura em unidades.",
 "type":"object","additionalProperties":False,"required":["gravity","jumpSpeed","maxFall","stepUp","stepDown","radius","maxGradient"],
 "properties":{"gravity":{"type":"integer","minimum":1,"maximum":1000000},"jumpSpeed":{"type":"integer","minimum":0,"maximum":2000000},
  "maxFall":{"type":"integer","minimum":1,"maximum":2000000},"stepUp":{"type":"integer","minimum":0,"maximum":1000000},
  "stepDown":{"type":"integer","minimum":0,"maximum":1000000},"maxGradient":{"description":"Inclinação máxima caminhável, em milésimos (1000 = 45°).","type":"integer","minimum":0,"maximum":10000},"radius":{"type":"integer","minimum":150000,"maximum":500000}}}
Z = {"type":"integer","minimum":-100000000,"maximum":1000000000000000}
VZ = {"description":"Velocidade vertical em unidades/tick.","type":"integer","minimum":-1000000000000000,"maximum":1000000000000000}

def physics_entity(e):
    e['properties']['z'] = copy.deepcopy(Z)
    e['properties']['vz'] = copy.deepcopy(VZ)
    e['properties']['grounded'] = {"type":"boolean"}
    i = e['required'].index('z') + 1
    e['required'][i:i] = ['vz','grounded'] if False else []
    e['required'] += ['vz','grounded']

def with_codes(node):
    if isinstance(node, dict):
        if node.get('enum') and 'INVALID_TICK' in node['enum'] and 'NOT_GROUNDED' not in node['enum']:
            node['enum'] += ['NOT_GROUNDED','ENTITY_OVERLAP']
        for v in node.values(): with_codes(v)
    elif isinstance(node, list):
        for v in node: with_codes(v)

# --- scenario 0.4.0
s = json.loads(text(load('scenario-0.3.schema.json')).replace('0.3.0','0.4.0'))
s['title'] = "rea.scenario 0.4.0 (EXPERIMENTAL, somente dados sintéticos; LOTE-045-B: terreno, gravidade e colisões sobre o espaço contínuo do 0.3.0). As versões 0.1.0, 0.2.0 e 0.3.0 são preservadas"
s['properties']['terrain'] = TERRAIN
s['properties']['physics'] = PHYSICS
s['required'] += ['terrain','physics']
s['$defs']['jump'] = JUMP
s['properties']['commands']['items']['oneOf'].append({"$ref":"#/$defs/jump"})
dump('scenario-0.4.schema.json', s)

# --- result 0.4.0
r = json.loads(text(load('result-0.3.schema.json')).replace('0.3.0','0.4.0'))
r['title'] = "rea.result 0.4.0 (EXPERIMENTAL; LOTE-045-B): o 0.3.0 com altura, velocidade vertical e contato com o chão"
physics_entity(r['$defs']['entity'])
with_codes(r)
dump('result-0.4.schema.json', r)

# --- save 0.3.0
v = text(load('save-0.2.schema.json'))
v = v.replace('urn:rea:contract:result:0.3.0','urn:rea:contract:result:0.4.0').replace('urn:rea:contract:scenario:0.3.0','urn:rea:contract:scenario:0.4.0')
v = v.replace('urn:rea:contract:save:0.2.0','urn:rea:contract:save:0.3.0')
sv = json.loads(v)
sv['properties']['version'] = {"const":"0.3.0"}
sv['properties']['migratedFrom']['oneOf'][1]['properties']['version'] = {"enum":["0.1.0","0.2.0"]}
sv['properties']['commands']['items']['oneOf'].append(json.loads(text(JUMP).replace('#/$defs/id','urn:rea:contract:result:0.4.0#/$defs/id')))
sv['title'] = "rea.save 0.3.0 (EXPERIMENTAL; LOTE-045-B): sessão com terreno e física. O 0.1.0 e o 0.2.0 são preservados"
dump('save-0.3.schema.json', sv)

# --- client response 0.4.0
c = json.loads(text(load('client-response-0.3.schema.json')).replace('0.3.0','0.4.0'))
c['title'] = "rea.client 0.4.0 (EXPERIMENTAL; LOTE-045-B): respostas do host para cenários com terreno e física"
physics_entity(c['$defs']['entity'])
c['$defs']['entity']['properties']['z'] = copy.deepcopy(Z)
st = c['$defs']['snapshot']['properties']['state']
st['properties']['terrain'] = {"$ref":"urn:rea:contract:scenario:0.4.0#/properties/terrain"}
st['properties']['physics'] = {"$ref":"urn:rea:contract:scenario:0.4.0#/properties/physics"}
with_codes(c)
dump('client-response-0.4.schema.json', c)
print('ok')
