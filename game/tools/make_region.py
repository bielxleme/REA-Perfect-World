"""Gerador determinístico da região explorável do LOTE-045-C (Vale dos Primeiros Passos). Conteúdo ORIGINAL e sintético.

Uso: python -B game/tools/make_region.py [--check]

Escreve em game/client:
  region-scenario.json  cenário rea.scenario 0.4.0 (Core): só superfícies de terreno e obstáculos, em inteiros.
  region-behavior-scenario.json  o mesmo cenário em rea.scenario 0.5.0 (LOTE-046-C): cada criatura ganha o bloco `behavior`,
                        com parâmetros EXPERIMENTAIS; o perfil é só configuração, independente do modelo visual.
  region-combat-scenario.json  o anterior em rea.scenario 0.6.0 (LOTE-047-A): o catálogo `attacks` e os ataques de cada
                        entidade, com tempos e alcances EXPERIMENTAIS.
  region-vitality-scenario.json  o cenário de missões em rea.scenario 0.13.0 (LOTE-050-A): o bloco `vitality`, com regeneração,
                        retorno e um ponto seguro ao lado da Guardiã Ilda; valores EXPERIMENTAIS.
  region-trainer-scenario.json  o cenário da jornada em rea.scenario 0.14.0 (LOTE052): a Instrutora Dalva e o bloco `trainer`, com
                        requisitos e preços EXPERIMENTAIS.
  region-merchant-scenario.json  o da instrutora em rea.scenario 0.15.0 (LOTE053): a Mercadora Tessa e o bloco `merchant`, com
                        preços de compra e venda EXPERIMENTAIS.
  region-travel-scenario.json  o da mercadora em rea.scenario 0.16.0 (LOTE055-B): o bloco `travel`, com os tetos EXPERIMENTAIS.
  region-long-travel-scenario.json  o mesmo em rea.scenario 0.17.0 (LOTE058-B): só o alcance (80 m) e o orçamento da busca (8000)
                        mudam, os limites EXPERIMENTAIS avaliados no LOTE058-A; terreno, entidades e regras são os mesmos.
  region-crafting-scenario.json  o da navegação longa em rea.scenario 0.18.0 (LOTE060-A): o Artesão Caio, a receita EXPERIMENTAL do
                        tônico e o bloco `crafting`; é o cenário padrão do cliente Godot desde o LOTE060-B (a oficina).
  region-art.json    manifesto de APRESENTAÇÃO (rea.region-art 0.1.0, fora de qualquer contrato do Core): caminhos,
                        árvores, pedras, acampamento e decoração. O Core nunca o lê; um tema gráfico futuro pode ignorá-lo
                        e desenhar as mesmas superfícies de outro jeito.
`--check` não escreve: regenera tudo na memória, confere byte a byte com os arquivos e roda as verificações geométricas.

Só +, -, *, / e sqrt (exatos em IEEE-754) entram nas contas, e o gerador de números é inteiro: a saída é idêntica em qualquer
máquina. Nada aqui é dado, regra ou constante do Perfect World (GOV-005: nenhuma ferramenta externa, nenhum recurso baixado).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
GAME = Path(__file__).resolve().parent.parent
CLIENT = GAME / "client"
TEMPLATE = CLIENT / "terrain-scenario.json"   # entidades, habilidades, itens e regras do 045-B são reaproveitados
M = 1_000_000
MASK = (1 << 64) - 1
SEED = 45
WORLD = 56                  # metros; 56 x 56
RIM = 4.0                   # anel de penhasco ao redor do vale (intransponível)
RIM_HEIGHT = 6.0
BASE = -2.0                 # piso do mundo (m): o Core nunca deixa o terreno abaixo da base, e o vale tem depressões
MAX_SURFACES = 256
STEP_ROW = 0.22             # degrau lateral máximo desejado entre faixas vizinhas (o Core sobe até 0,30)
STEP_HARD = 0.28
SEG_TOL = 0.08              # erro máximo da aproximação linear de cada faixa
HERO = (12.0, 41.4)
CAMP = (11.0, 46.0)
CREATURES = {"slime-a": (27.5, 32.5), "slime-b": (44.0, 37.0), "golem": (25.0, 11.0)}
# LOTE-046-C (EXPERIMENTAL): perfil; percepção, ataque, patrulha e perseguição em metros; ressurgimento em segundos.
BEHAVIOUR = {"slime-a": ("passive", 6.0, 1.5, 4.0, 8.0, 15), "slime-b": ("reactive", 6.0, 1.5, 4.0, 10.0, 15),
             "golem": ("aggressive", 8.0, 1.7, 3.0, 12.0, 30)}
# LOTE-047-A (EXPERIMENTAL): estilo; preparação, recuperação e intervalo em ticks (30/s); alcance em metros. O intervalo de
# 30 ticks é o dos ataques anteriores, para não mudar o ritmo do combate.
ATTACKS = {"sword": ("melee", 8, 12, 30, 1.6), "shot": ("ranged", 14, 12, 36, 8.0),
           "slam": ("melee", 12, 12, 30, 1.8), "smash": ("melee", 15, 15, 30, 2.0)}
ARMED = {"hero": ["sword", "shot"], "slime-a": ["slam"], "slime-b": ["slam"], "golem": ["smash"]}



# LOTE-047-B, EXPERIMENTAL: sete habilidades originais de demonstração (nomes e valores provisórios). Tempos em ticks, distâncias em metros.
def ability(name, title, text, cost, cast, recovery, cooldown, effects, target="enemy", reach=0.0, radius=0.0, level=1, animation="cast", learned=True):
    return {"id": name, "name": title, "description": text, "level": level, "learned": learned, "cost": cost, "cast": cast, "recovery": recovery,
            "cooldown": cooldown, "target": target, "range": reach, "radius": radius, "effects": effects, "animation": animation, "visual": name}


ABILITIES = [
    ability("power-strike", "Golpe potente", "Um golpe corpo a corpo carregado.", 3, 12, 12, 120, [{"kind": "damage", "power": 220}], reach=1.8, animation="strike"),
    ability("energy-burst", "Rajada de energia", "Conjura uma rajada contra um alvo distante.", 4, 36, 12, 90, [{"kind": "damage", "power": 180}], reach=9.0),
    ability("shock-wave", "Onda de impacto", "Atinge todos os inimigos em volta.", 5, 15, 15, 240, [{"kind": "damage", "power": 130}], "self", radius=3.5, animation="slam"),
    ability("recovery", "Recuperação", "Conjura uma cura em si.", 5, 30, 10, 300, [{"kind": "heal", "power": 400}], "self", animation="channel"),
    ability("fortify", "Fortificação", "Mais ataque e defesa por um tempo.", 4, 0, 8, 600,
            [{"kind": "buff", "stat": "attack", "power": 25, "duration": 450, "stacks": 1},
             {"kind": "buff", "stat": "defense", "power": 200, "duration": 450, "stacks": 1}], "self", animation="channel"),
    ability("weaken", "Enfraquecimento", "Reduz o ataque do alvo. Acumula até duas vezes.", 3, 12, 10, 150,
            [{"kind": "debuff", "stat": "attack", "power": 30, "duration": 360, "stacks": 2}], reach=8.0),
    ability("lasting-wound", "Ferida persistente", "Fere o alvo aos poucos. Acumula até três vezes.", 4, 10, 10, 90,
            [{"kind": "dot", "power": 40, "duration": 180, "period": 30, "stacks": 3}], reach=1.8, level=2, animation="strike"),
]

# Caminhos (m). Cada um é suavizado por Catmull-Rom; a altura do terreno é achatada ao longo deles.
PATHS = {
    "trilha-do-prado": [(12.5, 40.2), (17, 39.2), (23, 37.5), (29, 35), (33, 30), (32, 24), (31, 17), (33.5, 13.2), (37, 13.2), (41, 13.2), (46, 13.2)],
    "trilha-do-mirante": [(11, 40.2), (9, 35), (10.5, 28), (14, 22), (16, 17.5)],
    "volta-do-bosque": [(23, 37.5), (30, 41), (38, 42), (45, 38), (47, 31), (46, 24), (46, 20.5)],
}
PATH_WIDTH = 2.4
# Colinas: centro x, y, raios x, y, altura (m). Alongadas em y, porque a inclinação lateral entre faixas é a que limita.
HILLS = [(16, 16, 12, 24, 1.5), (38, 41, 9, 16, 0.7), (27, 26, 12, 12, -0.4), (49, 26, 7, 20, 0.5), (7, 24, 6, 16, 0.4)]
MESA = (42.0, 7.0, 51.0, 19.0, 3.0)          # x0, y0, x1, y1, altura absoluta do topo
RAMP = (34.0, 11.6, 42.0, 14.8)              # sobe até o topo da mesa
LEDGES = [(19.0, 29.5, 25.0, 32.0, 0.6), (36.0, 21.0, 40.0, 24.0, 0.75), (5.5, 14.0, 9.5, 18.0, 0.7), (21.0, 5.5, 25.0, 8.0, 0.5)]


def q(meters):
    """Metros -> unidades, em múltiplos de 1 mm."""
    return round(meters * 1000) * 1000


class Rng:
    def __init__(self, seed):
        self.s = (seed * 6364136223846793005 + 1442695040888963407) & MASK or 1

    def next(self):
        x = self.s
        x ^= x >> 12
        x ^= (x << 25) & MASK
        x ^= x >> 27
        self.s = x
        return (x * 2685821657736338717) & MASK

    def f(self):
        return (self.next() >> 11) / (1 << 53)

    def between(self, low, high):
        return low + (high - low) * self.f()

    def pick(self, options):
        return options[self.next() % len(options)]


def lattice(ix, iy, salt):
    h = (ix * 374761393 + iy * 668265263 + salt * 1442695040888963407) & MASK
    h = ((h ^ (h >> 13)) * 1274126177) & MASK
    h ^= h >> 16
    return (h >> 11) / (1 << 53)


def noise(x, y, salt):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = lattice(ix, iy, salt), lattice(ix + 1, iy, salt)
    c, d = lattice(ix, iy + 1, salt), lattice(ix + 1, iy + 1, salt)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def smooth(edge0, edge1, x):
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def catmull(points):
    out = []
    padded = [points[0], *points, points[-1]]
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        count = max(2, math.ceil(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
        for k in range(count):
            t = k / count
            out.append(tuple(0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t * t * t) for a in (0, 1)))
    out.append(tuple(float(v) for v in points[-1]))
    return out


SMOOTH_PATHS = {name: catmull(points) for name, points in PATHS.items()}


def nearest_on_paths(x, y):
    """Distância e ponto mais próximo da malha de caminhos."""
    best, where = 1e9, (x, y)
    for line in SMOOTH_PATHS.values():
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            px, py = ax + dx * t, ay + dy * t
            d = math.sqrt((x - px) * (x - px) + (y - py) * (y - py))
            if d < best:
                best, where = d, (px, py)
    return best, where


def raw(x, y):
    h = 0.5 * (noise(x / 16, y / 16, 1) - 0.5) + 0.1 * (noise(x / 7, y / 7, 2) - 0.5)
    for cx, cy, rx, ry, a in HILLS:
        d2 = ((x - cx) / rx) * ((x - cx) / rx) + ((y - cy) / ry) * ((y - cy) / ry)
        if d2 < 1:
            t = 1 - d2
            h += a * t * t * t
    return h


def ground(x, y):
    """Altura natural do vale (m): colinas e relevo suave, achatado no acampamento e ao longo dos caminhos."""
    h = raw(x, y)
    d, (px, py) = nearest_on_paths(x, y)
    w = 1 - smooth(1.6, 5.5, d)
    h = h * (1 - w) + raw(px, py) * w
    dc = math.sqrt((x - CAMP[0]) * (x - CAMP[0]) + (y - CAMP[1]) * (y - CAMP[1]))
    wc = 1 - smooth(6.5, 11.5, dc)
    return h * (1 - wc) + raw(*CAMP) * wc


# --- Geometria do Core, em unidades inteiras ---

def surface(x0, y0, x1, y1, h0, h1=None, axis="none"):
    return {"x0": q(x0), "y0": q(y0), "x1": q(x1), "y1": q(y1), "axis": axis, "h0": h0, "h1": h0 if h1 is None else h1}


def top_at(s, x, y):
    """Altura (unidades) da superfície no ponto, se o cobre; None se não."""
    if not (s["x0"] <= x <= s["x1"] and s["y0"] <= y <= s["y1"]):
        return None
    if s["axis"] == "none":
        return s["h0"]
    a0, a1 = (s["x0"], s["x1"]) if s["axis"] == "x" else (s["y0"], s["y1"])
    c = x if s["axis"] == "x" else y
    return s["h0"] + (s["h1"] - s["h0"]) * (c - a0) // (a1 - a0)


class Land:
    def __init__(self, surfaces):
        self.surfaces = surfaces
        self.base = q(BASE)

    def height(self, x, y):
        """Altura em metros no ponto (x, y em metros): a mais alta das superfícies."""
        ux, uy = round(x * M), round(y * M)
        best = self.base
        for s in self.surfaces:
            t = top_at(s, ux, uy)
            if t is not None and t > best:
                best = t
        return best / M

    def support(self, x, y, r):
        """Máximo sob o quadrado de meia-largura r (m) centrado em (x, y): como o Core."""
        best = self.base / M
        for s in self.surfaces:
            x0, x1 = max(s["x0"], round((x - r) * M)), min(s["x1"], round((x + r) * M))
            y0, y1 = max(s["y0"], round((y - r) * M)), min(s["y1"], round((y + r) * M))
            if x0 > x1 or y0 > y1:
                continue
            for cx in (x0, x1):
                for cy in (y0, y1):
                    top = top_at(s, cx, cy)
                    if top is not None:
                        best = max(best, top / M)
        return best


def build_rows():
    """Faixas de largura variável (1 a 4 m), cada uma partida em trechos de rampa linear ao longo de x."""
    interior = WORLD - 2 * RIM
    rows, y = [], RIM
    previous = None
    xs = [RIM + 0.5 * i for i in range(int(interior * 2) + 1)]
    end = WORLD - RIM
    while y < end - 1e-9:
        for width in (4.0, 3.0, 2.0, 1.5, 1.0):
            w = min(width, end - y)
            if 1e-9 < end - (y + w) < 1.0:
                continue   # não deixa uma faixa final fina demais
            center = y + w / 2
            profile = [ground(x, center) for x in xs]
            ahead = [ground(x, min(end - 0.5, y + w + 0.5)) for x in xs]   # uma faixa fina logo depois não pode ficar muito acima ou abaixo
            if (previous is None or max(abs(a - b) for a, b in zip(previous, profile)) <= STEP_ROW) and \
                    max(abs(a - b) for a, b in zip(ahead, profile)) <= STEP_ROW or width == 1.0:
                break
        rows.append((y, y + w, profile))
        previous = profile
        y += w
    out = []
    for y0, y1, profile in rows:
        i = 0
        while i < len(xs) - 1:
            j = i + 1
            while j + 1 < len(xs) and xs[j + 1] - xs[i] <= 26.0:
                a, b = profile[i], profile[j + 1]
                if max(abs(profile[k] - (a + (b - a) * (xs[k] - xs[i]) / (xs[j + 1] - xs[i]))) for k in range(i, j + 2)) > SEG_TOL:
                    break
                j += 1
            h0, h1 = q(profile[i]), q(profile[j])
            flat = abs(h1 - h0) <= 2000
            out.append(surface(xs[i], y0, xs[j], y1, h0, h0 if flat else h1, "none" if flat else "x"))
            i = j
    return out


def boxes_overlap(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def generate():
    ground_surfaces = build_rows()
    surfaces = list(ground_surfaces)
    land = Land(surfaces)
    fixed = []   # (x0, y0, x1, y1) em metros: pegadas que nada mais pode ocupar
    rim_ids, stone_ids = [], []
    for r in ((0, 0, WORLD, RIM), (0, WORLD - RIM, WORLD, WORLD), (0, RIM, RIM, WORLD - RIM), (WORLD - RIM, RIM, WORLD, WORLD - RIM)):
        rim_ids.append(len(surfaces))
        surfaces.append(surface(*r, q(RIM_HEIGHT)))
    # Mesa de pedra com rampa de acesso e degraus-pedra baixos (saltáveis).
    x0, y0, x1, y1, top = MESA
    stone_ids.append(len(surfaces))
    surfaces.append(surface(x0, y0, x1, y1, q(top)))
    fixed.append((x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5))
    rx0, ry0, rx1, ry1 = RAMP
    stone_ids.append(len(surfaces))
    surfaces.append(surface(rx0, ry0, rx1, ry1, q(land.support(rx0 + 0.3, (ry0 + ry1) / 2, 0.3)), q(top), "x"))
    fixed.append((rx0 - 0.5, ry0 - 0.5, rx1 + 0.5, ry1 + 0.5))
    for lx0, ly0, lx1, ly1, rise in LEDGES:
        base = max(land.support(x, y, 0.0) for x in (lx0, lx1) for y in (ly0, ly1))
        stone_ids.append(len(surfaces))
        surfaces.append(surface(lx0, ly0, lx1, ly1, q(base + rise)))
        fixed.append((lx0 - 0.8, ly0 - 0.8, lx1 + 0.8, ly1 + 0.8))

    props, claims = [], []
    rng = Rng(SEED)

    def claim(kind, cx, cy, w, d, rise, **extra):
        """Prop com obstáculo no Core: uma superfície plana de pegada w x d (m) e `rise` m acima do chão sob ela."""
        x0, y0, x1, y1 = cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2
        base = land.support(cx, cy, max(w, d) / 2)
        surfaces.append(surface(x0, y0, x1, y1, q(base + rise)))
        claims.append(len(surfaces) - 1)
        props.append({"kind": kind, "x": round(cx, 3), "y": round(cy, 3), "surface": len(surfaces) - 1, **extra})
        fixed.append((x0, y0, x1, y1))

    # Acampamento de acolhimento: fogueira, quatro lampiões, placa, barraca, dois troncos-banco e um muro baixo.
    cx, cy = CAMP
    claim("campfire", cx, cy, 1.2, 1.2, 0.45)
    for k, (lx, ly) in enumerate(((-3.4, -2.4), (3.4, -2.4), (3.4, 3.0), (-3.4, 3.0))):
        claim("lantern", cx + lx, cy + ly, 0.3, 0.3, 2.4, yaw=k * 90)
    claim("sign", cx - 2.0, cy - 4.4, 0.4, 0.3, 1.6, yaw=0)
    claim("tent", cx - 4.0, cy + 0.5, 2.8, 2.4, 1.6, yaw=90)
    claim("bench", cx, cy + 2.4, 1.8, 0.5, 0.4, yaw=0)
    claim("bench", cx, cy - 2.2, 1.8, 0.5, 0.4, yaw=180)
    claim("wall", cx + 4.0, cy + 0.5, 0.6, 3.2, 0.8, yaw=90)

    spawn_points = [HERO, *CREATURES.values()]

    def free(box, gap, margin_path, spawns=3.5):
        if box[0] < RIM + 0.8 or box[1] < RIM + 0.8 or box[2] > WORLD - RIM - 0.8 or box[3] > WORLD - RIM - 0.8:
            return False
        if any(boxes_overlap(box, f, gap) for f in fixed):
            return False
        mx, my = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        size = max(box[2] - box[0], box[3] - box[1]) / 2
        if nearest_on_paths(mx, my)[0] <= PATH_WIDTH / 2 + margin_path + size:
            return False
        if any(math.hypot(mx - sx, my - sy) < spawns + size for sx, sy in spawn_points):
            return False
        return math.hypot(mx - CAMP[0], my - CAMP[1]) > 9.5

    # Pedras: obstáculos de 0,5 a 1,8 m (as baixas se pulam), espalhadas pelas encostas e pelo prado.
    tries = 0
    while sum(1 for p in props if p["kind"] == "rock") < 16 and tries < 4000:
        tries += 1
        w, d = rng.between(1.0, 2.3), rng.between(1.0, 2.3)
        cx, cy = rng.between(RIM + 2, WORLD - RIM - 2), rng.between(RIM + 2, WORLD - RIM - 2)
        if free((cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2), 1.4, 0.6):
            claim("rock", cx, cy, w, d, rng.pick([0.5, 0.7, 0.9, 1.2, 1.5, 1.8]), variant=rng.next() % 3, yaw=rng.pick([0, 180]))
    # Árvores: mais densas ao norte e a oeste (bosque), esparsas no prado a sudeste.
    tries = 0
    while sum(1 for p in props if p["kind"] in ("pine", "oak", "birch")) < 50 and tries < 12000:
        tries += 1
        cx, cy = rng.between(RIM + 1.5, WORLD - RIM - 1.5), rng.between(RIM + 1.5, WORLD - RIM - 1.5)
        forest = smooth(0.35, 0.7, noise(cx / 14, cy / 14, 7)) * 0.7 + 0.3 * smooth(34, 14, cy) + 0.15
        if rng.f() > forest:
            continue
        if not free((cx - 0.35, cy - 0.35, cx + 0.35, cy + 0.35), 2.2, 0.9):
            continue
        high = land.height(cx, cy) > 0.8 or cy < 18
        kind = rng.pick(["pine", "pine", "oak"] if high else ["oak", "oak", "birch", "pine"])
        claim(kind, cx, cy, 0.7, 0.7, 3.4, scale=round(rng.between(0.85, 1.35), 3), yaw=rng.next() % 360, variant=rng.next() % 3)
    obstacles = [p for p in props if p["kind"] in ("pine", "oak", "birch", "rock")]

    # Decoração sem obstáculo: arbustos, tufos de grama e flores (atravessáveis, como é comum em jogos de exploração).
    def open_spot(cx, cy, gap, path_gap):
        box = (cx - gap, cy - gap, cx + gap, cy + gap)
        if cx < RIM + 0.6 or cy < RIM + 0.6 or cx > WORLD - RIM - 0.6 or cy > WORLD - RIM - 0.6:
            return False
        if any(boxes_overlap(box, f) for f in fixed):
            return False
        return nearest_on_paths(cx, cy)[0] > path_gap
    bushes, tufts, flowers = [], [], []
    tries = 0
    while len(bushes) < 70 and tries < 6000:
        tries += 1
        tree = rng.pick(obstacles)
        angle, dist = rng.between(0, 6.2831853), rng.between(1.3, 3.0)
        cx, cy = tree["x"] + dist * math.cos(angle), tree["y"] + dist * math.sin(angle)
        if open_spot(cx, cy, 0.5, 1.6):
            bushes.append([round(cx, 3), round(cy, 3), round(rng.between(0.6, 1.2), 2), rng.next() % 3])
    tries = 0
    while len(tufts) < 760 and tries < 20000:
        tries += 1
        cx, cy = rng.between(RIM, WORLD - RIM), rng.between(RIM, WORLD - RIM)
        if open_spot(cx, cy, 0.25, 1.25) and noise(cx / 3, cy / 3, 11) > 0.38:
            tufts.append([round(cx, 3), round(cy, 3), round(rng.between(0.7, 1.4), 2), rng.next() % 180])
    tries = 0
    while len(flowers) < 150 and tries < 4000:
        tries += 1
        px, py = rng.between(RIM + 2, WORLD - RIM - 2), rng.between(RIM + 2, WORLD - RIM - 2)
        if not open_spot(px, py, 0.4, 2.0):
            continue
        color = rng.next() % 4
        for _ in range(6):
            cx, cy = px + rng.between(-1.2, 1.2), py + rng.between(-1.2, 1.2)
            if open_spot(cx, cy, 0.2, 1.4) and len(flowers) < 150:
                flowers.append([round(cx, 3), round(cy, 3), color])
    # Fora do vale (só visual): árvores e pedras no topo do penhasco e no planalto, e montanhas ao longe.
    def outside(cx, cy):
        return not (RIM - 0.2 < cx < WORLD - RIM + 0.2 and RIM - 0.2 < cy < WORLD - RIM + 0.2)
    rim_trees, rim_rocks, peaks = [], [], []
    while len(rim_trees) < 170:
        cx, cy = rng.between(-26, WORLD + 26), rng.between(-26, WORLD + 26)
        if outside(cx, cy):
            rim_trees.append([round(cx, 2), round(cy, 2), round(rng.between(0.9, 1.7), 2), rng.pick(["pine", "pine", "oak"])])
    while len(rim_rocks) < 36:
        cx, cy = rng.between(-22, WORLD + 22), rng.between(-22, WORLD + 22)
        if outside(cx, cy):
            rim_rocks.append([round(cx, 2), round(cy, 2), round(rng.between(0.8, 2.4), 2), round(rng.between(0.5, 1.6), 2), rng.next() % 3])
    for k in range(22):
        angle = (k + rng.between(-0.3, 0.3)) / 22 * 6.2831853
        radius = rng.between(62, 96)
        peaks.append([round(28 + radius * math.cos(angle), 1), round(28 + radius * math.sin(angle), 1), round(rng.between(14, 26), 1), round(rng.between(16, 38), 1)])

    # Entidades: as do 045-B, em novas posições.
    document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document["seed"] = SEED
    document["world"] = {"width": WORLD, "height": WORLD}
    document["terrain"] = {"id": "first-steps-valley", "version": "0.1.0", "base": q(BASE), "surfaces": surfaces}
    for e in document["entities"]:
        x, y = HERO if e["id"] == "hero" else CREATURES[e["id"]]
        e["x"], e["y"] = q(x), q(y)

    terrain_digest = hashlib.sha256(json.dumps(document["terrain"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = {
        "contract": "rea.region-art", "version": "0.1.0", "synthetic": True,
        "note": "Apresentação apenas: o Core não lê este arquivo. Conteúdo original, gerado por game/tools/make_region.py.",
        "seed": SEED, "world": {"width": WORLD, "height": WORLD},
        "terrain": {"id": "first-steps-valley", "surfaces": len(surfaces), "sha256": terrain_digest},
        "outer": {"height": RIM_HEIGHT, "extent": 220},
        "camp": {"x": CAMP[0], "y": CAMP[1], "radius": 7.5},
        "paths": [{"id": name, "width": PATH_WIDTH, "points": [[round(x, 3), round(y, 3)] for x, y in line]} for name, line in SMOOTH_PATHS.items()],
        "stone": stone_ids, "rim": rim_ids,
        "props": props, "bushes": bushes, "tufts": tufts, "flowers": flowers,
        "rimTrees": rim_trees, "rimRocks": rim_rocks, "peaks": peaks,
        "tour": [{"id": "acolhimento", "x": HERO[0], "y": HERO[1]}, {"id": "prado", "x": 29.0, "y": 35.0}, {"id": "mirante", "x": 16.0, "y": 17.5},
                 {"id": "mesa", "x": 46.0, "y": 13.2}],
    }
    return document, manifest, land, ground_surfaces, claims


def verify(document, manifest, land, ground_surfaces, claims):
    surfaces = document["terrain"]["surfaces"]
    problems = []
    if len(surfaces) > MAX_SURFACES:
        problems.append(f"{len(surfaces)} superfícies (máx. {MAX_SURFACES})")
    for s in surfaces:
        if not (0 <= s["x0"] < s["x1"] <= WORLD * M and 0 <= s["y0"] < s["y1"] <= WORLD * M):
            problems.append(f"superfície fora do mundo: {s}")
        if s["axis"] != "none" and abs(s["h1"] - s["h0"]) > 0.45 * ((s["x1"] - s["x0"]) if s["axis"] == "x" else (s["y1"] - s["y0"])):
            problems.append(f"rampa íngreme demais (a região a quer caminhável): {s}")
    # Degrau lateral entre faixas vizinhas do chão, a cada 0,5 m.
    worst = 0.0
    for a in ground_surfaces:
        for b in ground_surfaces:
            if a is not b and abs(a["y1"] - b["y0"]) < 1000:
                for x in range(max(a["x0"], b["x0"]), min(a["x1"], b["x1"]) + 1, 500_000):
                    worst = max(worst, abs(top_at(a, x, a["y1"]) - top_at(b, x, b["y0"])) / M)
    if worst > STEP_HARD:
        problems.append(f"degrau lateral de {worst:.3f} m")
    # Caminhos: contínuos, suaves e livres.
    for line_name, line in SMOOTH_PATHS.items():
        last = None
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            steps = max(1, math.ceil(math.hypot(bx - ax, by - ay) / 0.2))
            for k in range(steps):
                x, y = ax + (bx - ax) * k / steps, ay + (by - ay) * k / steps
                h = land.support(x, y, 0.3)
                if last is not None and abs(h - last) > 0.26:
                    problems.append(f"{line_name}: salto de {abs(h - last):.2f} m em ({x:.1f}, {y:.1f})")
                last = h
                for c in claims:
                    s = surfaces[c]
                    if s["x0"] - 0.75 * M < x * M < s["x1"] + 0.75 * M and s["y0"] - 0.75 * M < y * M < s["y1"] + 0.75 * M:
                        problems.append(f"{line_name}: obstáculo {c} no caminho em ({x:.1f}, {y:.1f})")
                        break
    # Entidades sobre o chão livre, sem se sobrepor a obstáculos.
    for e in document["entities"]:
        x, y = e["x"] / M, e["y"] / M
        for c in claims:
            s = surfaces[c]
            if s["x0"] - 0.6 * M < e["x"] < s["x1"] + 0.6 * M and s["y0"] - 0.6 * M < e["y"] < s["y1"] + 0.6 * M:
                problems.append(f"{e['id']} começa dentro do obstáculo {c}")
        if not -0.5 < land.support(x, y, 0.3) < 1.5:
            problems.append(f"{e['id']} começa em altura estranha")
    for p in manifest["props"]:
        s = surfaces[p["surface"]]
        if not (s["x0"] <= p["x"] * M <= s["x1"] and s["y0"] <= p["y"] * M <= s["y1"]):
            problems.append(f"prop {p} fora da própria superfície")
    return problems, worst


def walk_commands(document, path_name="trilha-do-prado", jumps=(40, 130)):
    """Comandos de um percurso a pé pelo caminho, planejados em ponto flutuante sobre o movimento livre (exato enquanto nada
    bloqueia, e os caminhos são verificados livres). Quem confere a física de verdade é o Core, o validador independente e o
    teste de ponta a ponta, que exige chegar ao fim do caminho. Devolve (comandos no formato do cenário, ticks)."""
    hero = next(e for e in document["entities"] if e["id"] == "hero")
    x, y = hero["x"] / M, hero["y"] / M
    step = hero["speed"] / M / 30.0
    goals = SMOOTH_PATHS[path_name][1:]
    commands, last, tick = [], None, 0
    for gx, gy in goals:
        while math.hypot(gx - x, gy - y) > 0.35 and tick < 3000:
            heading = round(math.atan2(gy - y, gx - x) / (2 * math.pi) * 256) % 256
            if heading != last:
                commands.append({"tick": tick, "type": "steer", "entity": "hero", "heading": heading})
                last = heading
            x += step * math.cos(heading * 2 * math.pi / 256)
            y += step * math.sin(heading * 2 * math.pi / 256)
            tick += 1
    commands.append({"tick": tick, "type": "stop", "entity": "hero"})
    commands += [{"tick": t, "type": "jump", "entity": "hero"} for t in jumps]
    return sorted(commands, key=lambda c: c["tick"]), tick + 40


def behaving(document):
    """O cenário 0.5.0: o 0.4.0 com o comportamento de cada criatura. Nada mais muda, e a migração confere isso."""
    copy = json.loads(json.dumps(document))
    copy["version"] = "0.5.0"
    for e in copy["entities"]:
        if e["id"] in BEHAVIOUR:
            profile, perception, attack, patrol, leash, respawn = BEHAVIOUR[e["id"]]
            e["behavior"] = {"profile": profile, "perception": q(perception), "attackRange": q(attack), "patrol": q(patrol),
                             "leash": q(leash), "respawn": respawn * 30}
    return json.dumps(copy, indent=2) + "\n"


def fighting(document):
    """O cenário 0.6.0: o 0.5.0 com o ciclo de ataque. Nada mais muda, e a migração confere isso."""
    copy = json.loads(behaving(document))
    copy["version"] = "0.6.0"
    copy["attacks"] = [{"id": name, "style": style, "windup": windup, "recovery": recovery, "interval": interval, "range": q(reach)}
                       for name, (style, windup, recovery, interval, reach) in ATTACKS.items()]
    for e in copy["entities"]:
        e["attacks"] = ARMED[e["id"]]
    return json.dumps(copy, indent=2) + "\n"


def catalog(table=ABILITIES):
    """O bloco abilities do 0.7.0 a partir da tabela em metros."""
    return {"id": "valley", "version": "0.1.0", "entries": [json.loads(json.dumps({**a, "range": q(a["range"]), "radius": q(a["radius"])})) for a in table]}


def casting(document):
    """O cenário 0.7.0: o 0.6.0 com o catálogo de habilidades e o que cada um aprendeu. A migração confere que o resto é igual."""
    copy = json.loads(fighting(document))
    copy["version"] = "0.7.0"
    copy["abilities"] = catalog()
    for e in copy["entities"]:
        e["abilities"] = [a["id"] for a in ABILITIES] if e["kind"] == "character" else []
    return json.dumps(copy, indent=2) + "\n"


def item(name, label, description, category, subcategory, level=1, stack=1, bonus=None, effects=(), attack=None):
    """Uma definição de item (LOTE-048-A). O tipo de lugar é a própria categoria; a referência visual é o id, sem modelo ainda."""
    worn = category in ("weapon", "armor", "accessory")
    return {"id": name, "name": label, "description": description, "category": category, "subcategory": subcategory, "level": level,
            "fits": category if worn else None, "stack": stack, "bonus": bonus or {}, "effects": list(effects), "attack": attack, "visual": name}


# LOTE-048-A (EXPERIMENTAL). Os quatro primeiros são os itens do 0.7.0, com os mesmos números; os outros completam a demonstração:
# arma para substituir, requisito ainda não cumprido, consumível com efeito temporário e material.
ITEM_INTERVAL, CAPACITY = 30, 20
ITEM_SLOTS = [("weapon", "Arma", "weapon"), ("armor", "Armadura", "armor"), ("accessory-1", "Acessório 1", "accessory"), ("accessory-2", "Acessório 2", "accessory")]
ITEMS = [
    item("short-blade", "Lâmina Curta", "Leve e direta, boa para começar.", "weapon", "sword", bonus={"attack": 6, "strength": 1}, attack="sword"),
    item("padded-vest", "Colete Acolchoado", "Amortece pancadas.", "armor", "chest", bonus={"defense": 4, "vitality": 2}),
    item("lucky-charm", "Amuleto da Sorte", "Deixa quem usa mais ágil e atento.", "accessory", "charm", level=2, bonus={"agility": 2, "intellect": 2}),
    item("tonic", "Tônico", "Recupera um pouco de vida e de energia.", "consumable", "potion", stack=10,
         effects=[{"kind": "health", "amount": 40}, {"kind": "energy", "amount": 10}]),
    item("training-staff", "Cajado de Treino", "Bate pouco, mas ajuda a concentrar energia.", "weapon", "staff", bonus={"attack": 3, "intellect": 3}),
    item("long-blade", "Lâmina Longa", "Pesada: só para quem já tem prática.", "weapon", "sword", level=3, bonus={"attack": 12, "strength": 2}, attack="sword"),
    item("fury-draught", "Poção de Fúria", "Aumenta o ataque por alguns segundos.", "consumable", "potion", stack=5,
         effects=[{"kind": "buff", "stat": "attack", "power": 40, "duration": 300, "stacks": 1}]),
    item("slime-gel", "Gel de Slime", "Material sem uso por enquanto.", "material", "residue", stack=20),
]
STOCK = [("short-blade", 1), ("padded-vest", 1), ("lucky-charm", 1), ("training-staff", 1), ("long-blade", 1), ("tonic", 6), ("tonic", 3), ("fury-draught", 3), ("slime-gel", 12)]


def wares(table=ITEMS, interval=ITEM_INTERVAL):
    """O bloco items do 0.8.0."""
    return json.loads(json.dumps({"id": "valley", "version": "0.1.0", "interval": interval,
                                  "slots": [{"id": name, "name": label, "accepts": kind} for name, label, kind in ITEM_SLOTS], "entries": table}))


def stock(capacity=0, piles=()):
    return {"capacity": capacity, "items": [{"item": name, "quantity": quantity} for name, quantity in piles]}


def carrying(document):
    """O cenário 0.8.0: o 0.7.0 com itens por instância. Só mudam o catálogo e os inventários iniciais, e a migração confere o resto."""
    copy = json.loads(casting(document))
    copy["version"] = "0.8.0"
    copy["items"] = wares()
    for e in copy["entities"]:
        e["inventory"] = stock(CAPACITY, STOCK) if e["kind"] == "character" else stock()
    return json.dumps(copy, indent=2) + "\n"


# LOTE-048-B (EXPERIMENTAL, sem balanceamento). Um drop dura 2 minutos e se coleta a até 2 m. Chance em milésimos: 1000 é
# garantido. O slime-a pode não deixar nada; o slime-b sempre deixa gel; o golem sempre deixa Ouro e tônico.
LOOT_LIFETIME, LOOT_RANGE = 3600, 2_000_000
WORLD_CAPACITY = 10_000
LOOT_TABLES = [
    ("slime-a", (0, 6), [("slime-gel", 700, 1, 3), ("tonic", 200, 1, 1)]),
    ("slime-b", (8, 15), [("slime-gel", 1000, 2, 4), ("fury-draught", 300, 1, 1), ("lucky-charm", 100, 1, 1)]),
    ("golem", (20, 40), [("tonic", 1000, 1, 2), ("long-blade", 200, 1, 1), ("padded-vest", 150, 1, 1)]),
]


def loot(tables=LOOT_TABLES, lifetime=LOOT_LIFETIME, reach=LOOT_RANGE):
    """O bloco loot do 0.9.0."""
    return {"id": "valley-loot", "version": "0.1.0", "lifetime": lifetime, "range": reach, "tables": [
        {"entity": name, "gold": {"min": low, "max": high},
         "items": [{"item": item_id, "chance": chance, "min": fewest, "max": most} for item_id, chance, fewest, most in entries]}
        for name, (low, high), entries in tables]}


def looting(document):
    """O cenário 0.9.0: o 0.8.0 com as tabelas de recompensa; a migração confere que nada mais mudou."""
    copy = json.loads(carrying(document))
    copy["version"] = "0.9.0"
    copy["loot"] = loot()
    return json.dumps(copy, indent=2) + "\n"


def dropping(document):
    """O cenário 0.10.0 (LOTE-048-B-R1): o 0.9.0 com os drops sem prazo (lifetime 0); o prazo segue configurável."""
    copy = json.loads(looting(document))
    copy["version"] = "0.10.0"
    copy["loot"] = loot(lifetime=0)
    return json.dumps(copy, indent=2) + "\n"


def persisting(document):
    """O cenário 0.11.0 (LOTE-048-B-R2): o 0.10.0 com o chão persistente e o teto EXPERIMENTAL de 10.000 drops."""
    copy = json.loads(dropping(document))
    copy["version"] = "0.11.0"
    copy["loot"]["capacity"] = WORLD_CAPACITY
    return json.dumps(copy, indent=2) + "\n"


# LOTE-049-A (EXPERIMENTAL, conteúdo original de demonstração, sem balanceamento): dois NPCs perto do acampamento, dois diálogos e
# três missões em cadeia (interação; combate e coleta; combate). Recompensas só com itens que o catálogo já tem.
LORE_RANGE = 3_000_000
NPCS = [
    ("ilda", "Guardiã Ilda", ["dialogue", "quests"], (9.2, 42.6), 64, "dlg-ilda", "villager-warden"),
    ("bento", "Batedor Bento", ["dialogue", "quests"], (19.0, 36.0), 192, "dlg-bento", "villager-scout"),
]


def option(name, text, when=(), then=(), next_node=None):
    return {"id": name, "text": text, "when": list(when), "then": list(then), "next": next_node}


def status(quest, *states):
    return {"kind": "quest", "quest": quest, "is": list(states)}


def act(kind, quest):
    return {"kind": kind, "quest": quest}


DIALOGUES = [
    {"id": "dlg-ilda", "nodes": [
        {"id": "start", "text": "Bem-vindo ao Vale. Sou Ilda e cuido do acampamento. Precisa de algo?", "options": [
            option("ask-first", "Posso ajudar em alguma coisa?", [status("first-steps", "available")], [], "offer-first"),
            option("deliver-gel", "Os slimes foram afastados e trouxe o gel.", [status("slime-trouble", "ready")], [act("deliver", "slime-trouble")], "thanks"),
            option("deliver-golem", "A sentinela de pedra caiu.", [status("golem-watch", "ready")], [act("deliver", "golem-watch")], "thanks"),
            option("claim-gel", "Vim buscar a recompensa do gel que ficou guardada.", [status("slime-trouble", "pending")], [act("claim", "slime-trouble")], "thanks"),
            option("claim-golem", "Vim buscar a recompensa da sentinela.", [status("golem-watch", "pending")], [act("claim", "golem-watch")], "thanks"),
            option("bye", "Até mais."),
        ]},
        {"id": "offer-first", "text": "Nosso batedor, Bento, foi ao prado a leste e não deu notícias. Pode ver se ele está bem?", "options": [
            option("accept-first", "Vou procurá-lo.", [status("first-steps", "available")], [act("accept", "first-steps")], "accepted"),
            option("decline", "Agora não."),
        ]},
        {"id": "accepted", "text": "Obrigada. Siga a trilha do prado; ele costuma ficar perto das pedras.", "options": [option("ok", "Certo.")]},
        {"id": "thanks", "text": "Muito obrigada. O Vale fica mais tranquilo assim.", "options": [option("ok", "Disponha.")]},
    ]},
    {"id": "dlg-bento", "nodes": [
        {"id": "start", "text": "Ah, olá! Estou de olho no que se move pelo prado.", "options": [
            option("report", "A Ilda mandou saber de você.", [status("first-steps", "ready")], [act("deliver", "first-steps")], "slimes"),
            option("ask-slimes", "O que está acontecendo no prado?", [status("slime-trouble", "available")], [], "slimes"),
            option("ask-golem", "E aquela figura de pedra ao sul?", [status("golem-watch", "available")], [], "offer-golem"),
            option("claim-first", "Vim buscar a recompensa que ficou guardada.", [status("first-steps", "pending")], [act("claim", "first-steps")], "thanks"),
            option("bye", "Até logo."),
        ]},
        {"id": "slimes", "text": "Os slimes andam agitados. Derrote dois deles e junte gel; a Ilda sabe o que fazer com ele.", "options": [
            option("accept-slimes", "Deixe comigo.", [status("slime-trouble", "available")], [act("accept", "slime-trouble")], "good"),
            option("later", "Depois eu vejo."),
        ]},
        {"id": "offer-golem", "text": "Uma sentinela de pedra vigia o sul. Se estiver pronto, derrube-a e avise a Ilda.", "options": [
            option("accept-golem", "Estou pronto.", [status("golem-watch", "available")], [act("accept", "golem-watch")], "good"),
            option("later", "Ainda não."),
        ]},
        {"id": "good", "text": "Boa sorte. Cuidado por aí.", "options": [option("ok", "Obrigado.")]},
        {"id": "thanks", "text": "Valeu! Até a próxima.", "options": [option("ok", "Até.")]},
    ]},
]


def quest(name, title, summary, giver, receiver, objectives, experience, gold, items=(), level=1, requires=()):
    return {"id": name, "name": title, "summary": summary, "giver": giver, "receiver": receiver, "level": level, "requires": list(requires),
            "objectives": [{"kind": kind, "text": text, "targets": list(targets), "count": count} for kind, text, targets, count in objectives],
            "reward": {"experience": experience, "gold": gold, "items": [{"item": item_id, "quantity": quantity} for item_id, quantity in items]}}


QUESTS = [
    quest("first-steps", "Notícias do Batedor", "A Guardiã Ilda quer saber do batedor Bento, que foi ao prado.", "ilda", "bento",
          [("interact", "Encontrar o batedor Bento", ["bento"], 1)], 40, 15, [("tonic", 2)]),
    quest("slime-trouble", "Gosma no Prado", "Bento pediu para afastar os slimes e levar gel à Guardiã Ilda.", "bento", "ilda",
          [("defeat", "Derrotar slimes do prado", ["slime-a", "slime-b"], 2), ("collect", "Juntar gel de slime", ["slime-gel"], 16)],
          150, 60, [("fury-draught", 2)], requires=["first-steps"]),
    quest("golem-watch", "Sentinela de Pedra", "Derrubar a sentinela de pedra ao sul e avisar a Guardiã Ilda.", "bento", "ilda",
          [("defeat", "Derrubar a sentinela de pedra", ["golem"], 1)], 300, 120, [("lucky-charm", 1)], level=2, requires=["first-steps"]),
]


def lore(npcs=NPCS, dialogues=DIALOGUES, quests=QUESTS, reach=LORE_RANGE):
    """O bloco lore do 0.12.0."""
    return json.loads(json.dumps({"id": "valley-lore", "version": "0.1.0", "range": reach,
                                  "npcs": [{"id": name, "name": title, "roles": roles, "x": q(x), "y": q(y), "heading": heading, "dialogue": dialogue, "visual": visual}
                                           for name, title, roles, (x, y), heading, dialogue, visual in npcs],
                                  "dialogues": dialogues, "quests": quests}))


def questing(document):
    """O cenário 0.12.0 (LOTE-049-A): o 0.11.0 com NPCs, diálogos e missões; a migração confere que nada mais mudou."""
    copy = json.loads(persisting(document))
    copy["version"] = "0.12.0"
    copy["lore"] = lore()
    return json.dumps(copy, indent=2) + "\n"


# LOTE-050-A (EXPERIMENTAL, valores provisórios e sem balanceamento): regeneração de ~1 vida/s e ~0,67 energia/s, a mesma em combate e
# fora dele; retorno 5 s depois da queda, com 50% da vida máxima e a energia de antes; um só ponto seguro, ao lado da Guardiã Ilda.
# LOTE-050-A-R2 (EXPERIMENTAL): no 0.13.0, a Onda de Impacto usa o alvo válido selecionado só como guia de aproximação, com 1 m de margem.
REGENERATION = {"interval": 90, "life": 3, "energy": 2}
REVIVAL = {"delay": 150, "life": 500}
HAVENS = [("ilda-camp", "Acampamento da Ilda", (10.6, 43.4), 192, True)]
SHOCK_WAVE_APPROACH_MARGIN = 1.0


def vitality(havens=HAVENS):
    """O bloco vitality do 0.13.0."""
    return {"id": "valley-vitality", "version": "0.1.0", "regeneration": dict(REGENERATION), "revival": dict(REVIVAL),
            "havens": [{"id": name, "name": title, "x": q(x), "y": q(y), "heading": heading, "unlocked": unlocked}
                       for name, title, (x, y), heading, unlocked in havens]}


def hybrid_ability(entry, margin=SHOCK_WAVE_APPROACH_MARGIN):
    """Acrescenta a configuração híbrida do 0.13.0 logo após `radius`, preservando a ordem determinística das chaves."""
    out = {}
    for key, value in entry.items():
        out[key] = value
        if key == "radius":
            out["approachSelectedTarget"] = True
            out["approachMargin"] = q(margin)
    return out


def vitalizing(document):
    """O cenário 0.13.0 (LOTE-050-A / R2): o 0.12.0 com regeneração, ponto seguro e aproximação híbrida da Onda de Impacto."""
    copy = json.loads(questing(document))
    copy["version"] = "0.13.0"
    copy["abilities"]["entries"] = [hybrid_ability(a) if a["id"] == "shock-wave" else a for a in copy["abilities"]["entries"]]
    copy["vitality"] = vitality()
    return json.dumps(copy, indent=2) + "\n"


# LOTE-050-B (EXPERIMENTAL): primeira jornada jogável integrada no Vale, sobre o 0.13.0, com kit inicial enxuto
# (sem gel pré-carregado nem itens de nível mais alto) e meta de coleta compatível com os slimes do prado.
JOURNEY_STOCK = [("short-blade", 1), ("padded-vest", 1), ("tonic", 5)]


def journey(document):
    """O cenário 0.13.0 da jornada (LOTE-050-B): o 0.13.0 com kit básico do personagem e coleta ajustada."""
    copy = json.loads(vitalizing(document))
    for e in copy["entities"]:
        if e["kind"] == "character":
            e["inventory"] = stock(CAPACITY, JOURNEY_STOCK)
    for q_def in copy["lore"]["quests"]:
        if q_def["id"] == "slime-trouble":
            for obj in q_def["objectives"]:
                if obj["kind"] == "collect":
                    obj["count"] = 4
    return json.dumps(copy, indent=2) + "\n"


# LOTE052 (EXPERIMENTAL, valores sintéticos e sem balanceamento; nenhum preço ou nível é do PW): a instrutora do acampamento. Quem
# começa agora sabe quatro habilidades e aprende as outras três com ela; quem vem de um save anterior continua sabendo as sete.
TRAINER = ("dalva", "Instrutora Dalva", ["dialogue", "trainer"], (16.0, 43.0), 128, "dlg-dalva", "villager-trainer")
TRAINER_START = ["power-strike", "energy-burst", "shock-wave", "recovery"]
TRAINER_DIALOGUE = {"id": "dlg-dalva", "nodes": [
    {"id": "start", "text": "Sou Dalva. Ensino o que sei a quem se dedica: veja as lições abaixo.", "options": [
        option("learn-fortify", "Quero a primeira lição: Fortificar.", then=[{"kind": "learn", "offer": "teach-fortify"}], next_node="learned"),
        option("ask-price", "Como consigo Ouro para as lições?", next_node="price"),
        option("bye", "Até mais."),
    ]},
    {"id": "price", "text": "Ajude a Ilda e o Bento, e recolha o que as criaturas deixam no prado.", "options": [
        option("back", "Quero ver as lições.", next_node="start"), option("ok", "Entendi.")]},
    {"id": "learned", "text": "Muito bem. A habilidade já está na sua barra.", "options": [
        option("back", "Quero ver as outras lições.", next_node="start"), option("ok", "Obrigado.")]},
]}
OFFERS = [
    ("teach-fortify", "fortify", 10, [], []),
    ("teach-weaken", "weaken", 20, [("slime-gel", 2)], [status("first-steps", "done")]),
    ("teach-wound", "lasting-wound", 40, [], [{"kind": "level", "min": 2}]),
]


def training(document):
    """O cenário 0.14.0 (LOTE052): o da jornada com a instrutora, as ofertas dela e menos habilidades sabidas no começo."""
    copy = json.loads(journey(document))
    copy["version"] = "0.14.0"
    extra = lore([TRAINER], [TRAINER_DIALOGUE], [])
    copy["lore"]["npcs"] += extra["npcs"]
    copy["lore"]["dialogues"] += extra["dialogues"]
    for e in copy["entities"]:
        if e["kind"] == "character":
            e["abilities"] = list(TRAINER_START)
    copy["trainer"] = {"id": "valley-trainer", "version": "0.1.0", "offers": [
        {"id": name, "npc": TRAINER[0], "ability": taught, "when": when, "gold": gold, "items": [{"item": i, "quantity": n} for i, n in items]}
        for name, taught, gold, items, when in OFFERS]}
    return json.dumps(copy, indent=2) + "\n"


# LOTE053 (EXPERIMENTAL, valores sintéticos e sem balanceamento; nenhum preço é do PW): a mercadora do acampamento, entre a fogueira e
# os troncos. O estoque não acaba. Toda venda paga menos que a compra do mesmo item: comprar e revender perde Ouro.
MERCHANT = ("tessa", "Mercadora Tessa", ["dialogue", "merchant"], (13.0, 45.6), 192, "dlg-tessa", "villager-merchant")
MERCHANT_DIALOGUE = {"id": "dlg-tessa", "nodes": [
    {"id": "start", "text": "Sou Tessa. Compro o que você não usa e vendo o que faz falta na estrada.", "options": [
        option("ask-goods", "O que você não compra?", next_node="goods"), option("bye", "Até mais.")]},
    {"id": "goods", "text": "Nada que esteja no seu corpo, nada que seja só seu e nada que uma missão ainda espere de você.", "options": [
        option("back", "Quero ver as mercadorias.", next_node="start"), option("ok", "Entendi.")]},
]}
GOODS = [  # oferta, item, compra (o personagem paga), venda (o personagem recebe); None: não negocia
    ("sell-tonic", "tonic", 4, 1), ("sell-draught", "fury-draught", 12, 4), ("sell-blade", "short-blade", 15, 5), ("sell-vest", "padded-vest", 18, 6),
    ("sell-staff", "training-staff", 30, 10), ("sell-long-blade", "long-blade", 60, 20), ("take-gel", "slime-gel", None, 1),
]
LOCKED = [("lucky-charm", "bound")]


def trading(document):
    """O cenário 0.15.0 (LOTE053): o da instrutora com a mercadora, os preços dela e o que nunca se vende."""
    copy = json.loads(training(document))
    copy["version"] = "0.15.0"
    extra = lore([MERCHANT], [MERCHANT_DIALOGUE], [])
    copy["lore"]["npcs"] += extra["npcs"]
    copy["lore"]["dialogues"] += extra["dialogues"]
    copy["merchant"] = {"id": "valley-merchant", "version": "0.1.0",
                        "offers": [{"id": name, "npc": MERCHANT[0], "item": goods, "buy": buy, "sell": sell} for name, goods, buy, sell in GOODS],
                        "locked": [{"item": name, "reason": reason} for name, reason in LOCKED]}
    return json.dumps(copy, indent=2) + "\n"


# LOTE055-B: os limites da viagem até um ponto, os tetos EXPERIMENTAIS do Core (o mesmo bloco que o LOTE055-A conferiu no Vale).
TRAVEL = {"id": "valley-travel", "version": "0.1.0", "range": 30 * M, "search": 4000}


def travelling(document):
    """O cenário 0.16.0 (LOTE055-B): o da mercadora com o bloco `travel`; nada mais muda, e o save dela migra para ele."""
    copy = json.loads(trading(document))
    copy["version"] = "0.16.0"
    copy["travel"] = dict(TRAVEL)
    return json.dumps(copy, indent=2) + "\n"


# LOTE058-B: os tetos da navegação longa que o LOTE058-A avaliou no Vale (diagonal de 79 m; maior busca medida 7840).
LONG_TRAVEL = {"id": "valley-travel", "version": "0.1.0", "range": 80 * M, "search": 8000}


def long_travelling(document):
    """O cenário 0.17.0 (LOTE058-B): o 0.16.0 com os tetos da navegação longa; o save do 0.16.0 e o da mercadora migram para ele."""
    copy = json.loads(travelling(document))
    copy["version"] = "0.17.0"
    copy["travel"] = dict(LONG_TRAVEL)
    return json.dumps(copy, indent=2) + "\n"


# LOTE060-A (EXPERIMENTAL): o artesão do acampamento. Só a receita do tônico, que o gel de slime já sustenta; o catálogo do Vale não tem
# tecido nem couro, e a receita sintética do colete fica restrita às fixtures técnicas. Sem interface de oficina (LOTE060-B).
CRAFTER = ("caio", "Artesão Caio", ["dialogue", "crafter"], (15.0, 46.5), 192, "dlg-caio", "villager-trainer")
CRAFTER_DIALOGUE = {"id": "dlg-caio", "nodes": [
    {"id": "start", "text": "Sou Caio. Traga o que os slimes deixam e eu mostro o que dá para fazer.", "options": [option("bye", "Até mais.")]},
]}
RECIPES = [("brew-tonic", [("slime-gel", 3)], ("tonic", 1))]  # receita, materiais, produto


def crafting(document):
    """O cenário 0.18.0 (LOTE060-A): o da navegação longa com o artesão e a receita; o save do 0.17.0 migra para ele."""
    copy = json.loads(long_travelling(document))
    copy["version"] = "0.18.0"
    extra = lore([CRAFTER], [CRAFTER_DIALOGUE], [])
    copy["lore"]["npcs"] += extra["npcs"]
    copy["lore"]["dialogues"] += extra["dialogues"]
    copy["crafting"] = {"id": "valley-crafting", "version": "0.1.0", "recipes": [
        {"id": name, "npc": CRAFTER[0], "when": [], "inputs": [{"item": i, "quantity": n} for i, n in inputs],
         "output": {"item": output[0], "quantity": output[1]}} for name, inputs, output in RECIPES]}
    return json.dumps(copy, indent=2) + "\n"


def render(document, manifest):
    return json.dumps(document, indent=2) + "\n", json.dumps(manifest, separators=(",", ":")) + "\n"


def main():
    document, manifest, land, ground_surfaces, claims = generate()
    problems, lateral = verify(document, manifest, land, ground_surfaces, claims)
    scenario, art = render(document, manifest)
    print(json.dumps({"surfaces": len(document["terrain"]["surfaces"]), "ground": len(ground_surfaces), "obstacles": len(claims),
                      "lateralStepMax": round(lateral, 3), "scenarioBytes": len(scenario.encode()), "artBytes": len(art.encode()),
                      "terrainSha256": manifest["terrain"]["sha256"]}))
    if problems:
        print("\n".join(problems[:40]))
        raise SystemExit(f"FAIL {len(problems)} problemas")
    if "--check" in sys.argv:
        same = (CLIENT / "region-scenario.json").read_bytes() == scenario.encode() and (CLIENT / "region-art.json").read_bytes() == art.encode() \
            and (CLIENT / "region-behavior-scenario.json").read_bytes() == behaving(document).encode() \
            and (CLIENT / "region-combat-scenario.json").read_bytes() == fighting(document).encode() \
            and (CLIENT / "region-abilities-scenario.json").read_bytes() == casting(document).encode() \
            and (CLIENT / "region-items-scenario.json").read_bytes() == carrying(document).encode() \
            and (CLIENT / "region-loot-scenario.json").read_bytes() == looting(document).encode() \
            and (CLIENT / "region-drops-scenario.json").read_bytes() == dropping(document).encode() \
            and (CLIENT / "region-world-scenario.json").read_bytes() == persisting(document).encode() \
            and (CLIENT / "region-quests-scenario.json").read_bytes() == questing(document).encode() \
            and (CLIENT / "region-vitality-scenario.json").read_bytes() == vitalizing(document).encode() \
            and (CLIENT / "region-journey-scenario.json").read_bytes() == journey(document).encode() \
            and (CLIENT / "region-trainer-scenario.json").read_bytes() == training(document).encode() \
            and (CLIENT / "region-merchant-scenario.json").read_bytes() == trading(document).encode() \
            and (CLIENT / "region-travel-scenario.json").read_bytes() == travelling(document).encode() \
            and (CLIENT / "region-long-travel-scenario.json").read_bytes() == long_travelling(document).encode() \
            and (CLIENT / "region-crafting-scenario.json").read_bytes() == crafting(document).encode()
        if not same:
            raise SystemExit("FAIL os arquivos gerados diferem dos versionados")
        print("região: arquivos idênticos aos regenerados; verificações geométricas ok")
        return
    (CLIENT / "region-scenario.json").write_text(scenario, encoding="utf-8", newline="\n")
    (CLIENT / "region-art.json").write_text(art, encoding="utf-8", newline="\n")
    (CLIENT / "region-behavior-scenario.json").write_text(behaving(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-abilities-scenario.json").write_text(casting(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-items-scenario.json").write_text(carrying(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-loot-scenario.json").write_text(looting(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-drops-scenario.json").write_text(dropping(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-world-scenario.json").write_text(persisting(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-quests-scenario.json").write_text(questing(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-vitality-scenario.json").write_text(vitalizing(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-journey-scenario.json").write_text(journey(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-trainer-scenario.json").write_text(training(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-merchant-scenario.json").write_text(trading(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-travel-scenario.json").write_text(travelling(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-long-travel-scenario.json").write_text(long_travelling(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-crafting-scenario.json").write_text(crafting(document), encoding="utf-8", newline="\n")
    (CLIENT / "region-combat-scenario.json").write_text(fighting(document), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
