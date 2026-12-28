namespace Rea.Core.Spatial;

/// <summary>
/// LOTE058: o que as buscas de uma mesma decisão disseram além do ponto. <see cref="Exhausted"/>: alguma parou no limite de
/// células ainda tendo o que abrir. Não muda o que se encontra.
/// </summary>
internal sealed class SearchReport
{
    public bool Exhausted { get; set; }
}

/// <summary>
/// LOTE-046-C (EXPERIMENTAL): linha de visão e rota das criaturas sobre a geometria do LOTE-045-B. Só inteiros, sem
/// relógio e sem sorteio: a mesma geometria e as mesmas posições dão sempre a mesma resposta. O cache de arestas é
/// derivado do terreno (que não muda) e não faz parte do estado.
/// </summary>
public static class Navigation
{
    /// <summary>Lado da célula da grade de rota.</summary>
    public const long Cell = 500_000;

    /// <summary>Intervalo entre as amostras de um trecho, menor que o corpo: nada é pulado.</summary>
    public const long Sample = 250_000;

    /// <summary>Altura dos olhos acima dos pés: degraus baixos não escondem; paredes, árvores e pedras escondem.</summary>
    public const long SightHeight = 700_000;

    /// <summary>Quantos pontos à frente da rota podem ser ligados em linha reta.</summary>
    public const int LookAhead = 8;

    // Os quatro lados primeiro, depois as diagonais; a ordem faz parte do resultado.
    private static readonly (int X, int Y)[] Around = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)];

    /// <summary>
    /// Nenhuma superfície passa da linha que vai dos olhos de um aos olhos do outro. Exato: o trecho da linha sobre cada
    /// retângulo é calculado em frações, e como a altura da rampa e a da linha são lineares basta conferir as pontas.
    /// </summary>
    public static bool LineOfSight(Terrain terrain, Body from, Body to)
    {
        ArgumentNullException.ThrowIfNull(terrain);
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(to);
        long ax = from.X, ay = from.Y, az = from.Z + SightHeight;
        long dx = to.X - ax, dy = to.Y - ay, dz = to.Z + SightHeight - az;
        foreach (var s in terrain.Surfaces)
        {
            var (low, high) = ((N: 0L, D: 1L), (N: 1L, D: 1L));
            if (!Clip(ax, dx, s.X0, s.X1, ref low, ref high) || !Clip(ay, dy, s.Y0, s.Y1, ref low, ref high) || !Less(low, high))
            {
                continue;
            }

            if (Above(s, ax, ay, az, dx, dy, dz, low) || Above(s, ax, ay, az, dx, dy, dz, high))
            {
                return false;
            }
        }

        return true;
    }

    /// <summary>
    /// Um corpo anda em linha reta de a até b: sem parede, sem queda maior que o degrau de descida, dentro do mundo e sem
    /// passar por cima de outro corpo de <paramref name="others"/>. <paramref name="leaning"/> (só por <see cref="Recover"/>): se em a
    /// ele só se apoia na beira de algo (<see cref="Ground.Below"/>), pode sair dela uma vez, até o chão que já tem sob o centro.
    /// Quem passa o centro para cima do apoio perde a saída: dali vale o degrau de descida.
    /// </summary>
    public static bool Straight(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long ax, long ay, long bx, long by, bool leaning = false)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(others);
        var (physics, terrain) = (rules.Physics!, rules.Terrain!);
        long dx = bx - ax, dy = by - ay;
        var steps = Math.Max(1, (Math.Max(Math.Abs(dx), Math.Abs(dy)) + Sample - 1) / Sample);
        var z = Ground.Support(terrain, ax, ay, physics.Radius);
        var ground = leaning ? Ground.Below(terrain, physics, ax, ay) : null;
        for (long k = 1; k <= steps; k++)
        {
            long x = ax + Ground.FloorDiv(dx * k, steps), y = ay + Ground.FloorDiv(dy * k, steps);
            if (!Field.Inside(rules.Combat.World, x, y) || Ground.Blocked(terrain, physics, x, y, z) || Taken(others, x, y, physics.Radius) || rules.Lore?.Blocks(x, y, physics.Radius) == true)
            {
                return false;
            }

            var support = Ground.Support(terrain, x, y, physics.Radius);
            if (support < z - physics.StepDown)
            {
                if (ground is not { } low || support < low - physics.StepDown)
                {
                    return false;
                }

                ground = null;
            }
            else if (ground is not null)
            {
                ground = Ground.Below(terrain, physics, x, y);
            }

            z = support;
        }

        return true;
    }

    /// <summary>
    /// O próximo ponto para quem está em (fromX, fromY) e quer chegar a (goalX, goalY): o próprio destino se a linha reta
    /// serve; senão, um ponto de uma rota A* na grade, limitada a <paramref name="limit"/> células abertas e, se
    /// <paramref name="bound"/> for positivo, ao disco em torno de (centerX, centerY). Nulo: não há rota dentro do limite.
    /// <paramref name="accept"/> aceita outra célula além da do destino (chegar perto do alvo, com visão).
    /// <paramref name="leaning"/> vale só para os trechos que saem da posição real, como em <see cref="Straight"/>.
    /// </summary>
    public static (long X, long Y)? Next(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long fromX, long fromY,
        long goalX, long goalY, Func<long, long, bool>? accept, long centerX, long centerY, long bound, int limit, bool leaning = false) =>
        Step(rules, others, fromX, fromY, goalX, goalY, accept, centerX, centerY, bound, limit, leaning, null);

    private static (long X, long Y)? Step(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long fromX, long fromY,
        long goalX, long goalY, Func<long, long, bool>? accept, long centerX, long centerY, long bound, int limit, bool leaning, SearchReport? report)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(others);
        if (Straight(rules, others, fromX, fromY, goalX, goalY, leaning))
        {
            return (goalX, goalY);
        }

        var path = Search(rules, others, fromX, fromY, goalX, goalY, accept, centerX, centerY, bound, limit, leaning, report);
        if (path is null)
        {
            return null;
        }

        if (path.Count == 0)
        {
            return (goalX, goalY);
        }

        for (var i = Math.Min(LookAhead, path.Count) - 1; i > 0; i--)
        {
            if (Straight(rules, others, fromX, fromY, path[i].X, path[i].Y, leaning))
            {
                return path[i];
            }
        }

        return path[0];
    }

    /// <summary>
    /// <see cref="Next"/> para quem anda até um ponto a mando do jogador (viagem e coleta): a grade não volta pela célula de onde
    /// sai, então num canto apertado primeiro vai ao centro dela.
    /// </summary>
    internal static (long X, long Y)? Route(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long fromX, long fromY,
        long goalX, long goalY, Func<long, long, bool>? accept, int limit, bool leaning = false, SearchReport? report = null)
    {
        (long X, long Y)? From(long x, long y) => Step(rules, others, x, y, goalX, goalY, accept, 0, 0, 0, limit, leaning, report);

        if (From(fromX, fromY) is { } way)
        {
            return way;
        }

        var (cx, cy) = ((fromX / Cell * Cell) + (Cell / 2), (fromY / Cell * Cell) + (Cell / 2));
        return (cx != fromX || cy != fromY) && Straight(rules, others, fromX, fromY, cx, cy, leaning) && From(cx, cy) is not null ? (cx, cy) : null;
    }

    /// <summary>
    /// LOTE055-B-R1/R2: a única recuperação de posição inicial, chamada por viagem, ataque e coleta depois que a busca normal de
    /// cada um falhou. Com o corpo só encostado na beira de algo baixo (<see cref="Ground.Below"/>, como no ponto de retorno do
    /// Vale), procura outra vez podendo descer dela para o chão que ele já tem sob o centro. Só a saída muda: o resto da rota tem
    /// os mesmos limites, e quem move o corpo continua sendo a física. Só nos cenários com viagem (0.16.0): os anteriores têm
    /// saves publicados, que precisam reproduzir os comandos como foram.
    /// </summary>
    internal static (long X, long Y)? Recover(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long fromX, long fromY,
        long goalX, long goalY, Func<long, long, bool>? accept, int limit, SearchReport? report = null) =>
        rules.Travel is not null && !rules.WithoutRecovery && Ground.Below(rules.Terrain!, rules.Physics!, fromX, fromY) is not null
            ? Route(rules, others, fromX, fromY, goalX, goalY, accept, limit, leaning: true, report)
            : null;

    public static bool Far(long x, long y, long fromX, long fromY, long distance)
    {
        Int128 dx = x - fromX, dy = y - fromY;
        return (dx * dx) + (dy * dy) > (Int128)distance * distance;
    }

    private static List<(long X, long Y)>? Search(SpatialRules rules, IReadOnlyList<(long X, long Y)> others, long fromX, long fromY,
        long goalX, long goalY, Func<long, long, bool>? accept, long centerX, long centerY, long bound, int limit, bool leaning,
        SearchReport? report)
    {
        var world = rules.Combat.World;
        int width = (int)(world.Width * Motion.Unit / Cell), height = (int)(world.Height * Motion.Unit / Cell);
        var radius = rules.Physics!.Radius;
        int goal = Index(goalX, goalY), start = Index(fromX, fromY);
        var from = new Dictionary<int, int> { [start] = -1 };
        var cost = new Dictionary<int, int> { [start] = 0 };
        var closed = new HashSet<int>();
        var open = new PriorityQueue<int, (int F, int H, int Order)>();
        var order = 0;
        open.Enqueue(start, (Heuristic(start), Heuristic(start), order));
        while (closed.Count < limit && open.TryDequeue(out var node, out _))
        {
            if (!closed.Add(node))
            {
                continue;
            }

            // A primeira célula vale pela posição real: junto a uma parede o centro dela pode cair dentro da parede.
            var (i, j) = (node % width, node / width);
            var (x, y) = node == start ? (fromX, fromY) : Center(i, j);
            if (node == goal || (accept is not null && node != start && accept(x, y)) || Beside(node, x, y))
            {
                var path = new List<(long X, long Y)>();
                for (var at = node; at != start; at = from[at])
                {
                    path.Add(Center(at % width, at / width));
                }

                path.Reverse();
                return path;
            }

            for (var direction = 0; direction < Around.Length; direction++)
            {
                var (sx, sy) = Around[direction];
                var (ni, nj) = (i + sx, j + sy);
                if (ni < 0 || nj < 0 || ni >= width || nj >= height)
                {
                    continue;
                }

                var next = (nj * width) + ni;
                var (nx, ny) = Center(ni, nj);
                if (closed.Contains(next) || Taken(others, nx, ny, radius) || rules.Lore?.Blocks(nx, ny, radius) == true || (bound > 0 && Far(nx, ny, centerX, centerY, bound))
                    || !Walkable(node, direction, x, y, nx, ny))
                {
                    continue;
                }

                // Uma diagonal só vale se os dois lados também valem: não se corta quina.
                if (sx != 0 && sy != 0)
                {
                    var (hx, hy) = Center(ni, j);
                    var (vx, vy) = Center(i, nj);
                    if (!Walkable(node, sx > 0 ? 0 : 2, x, y, hx, hy) || !Walkable(node, sy > 0 ? 1 : 3, x, y, vx, vy))
                    {
                        continue;
                    }
                }

                var spent = cost[node] + (sx != 0 && sy != 0 ? 14 : 10);
                if (!cost.TryGetValue(next, out var known) || spent < known)
                {
                    cost[next] = spent;
                    from[next] = node;
                    var h = Heuristic(next);
                    open.Enqueue(next, (spent + h, h, ++order));
                }
            }
        }

        // LOTE058: parou no limite com células ainda por abrir? Então não provou que não há caminho.
        if (report is not null)
        {
            while (open.TryDequeue(out var left, out _))
            {
                if (!closed.Contains(left))
                {
                    report.Exhausted = true;
                    break;
                }
            }
        }

        return null;

        // As arestas entre centros são do terreno e ficam em cache; as que saem da posição real, não.
        bool Walkable(int node, int direction, long ax, long ay, long bx, long by) =>
            node == start ? Straight(rules, [], ax, ay, bx, by, leaning) : Edge(rules, node, direction, ax, ay, bx, by);

        // O destino encostado numa parede tem o centro da célula dentro dela: basta chegar ao lado e ir em linha reta.
        bool Beside(int node, long px, long py) =>
            Math.Abs(px - goalX) <= Cell && Math.Abs(py - goalY) <= Cell && Straight(rules, [], px, py, goalX, goalY, leaning && node == start);

        int Index(long px, long py) => ((int)Math.Clamp(py / Cell, 0, height - 1) * width) + (int)Math.Clamp(px / Cell, 0, width - 1);

        int Heuristic(int node)
        {
            int ex = Math.Abs((node % width) - (goal % width)), ey = Math.Abs((node / width) - (goal / width));
            return (10 * Math.Max(ex, ey)) + (4 * Math.Min(ex, ey));
        }
    }

    private static (long X, long Y) Center(int i, int j) => ((i * Cell) + (Cell / 2), (j * Cell) + (Cell / 2));

    private static bool Edge(SpatialRules rules, int node, int direction, long ax, long ay, long bx, long by)
    {
        var cache = rules.Autonomy!.Edges;
        var key = (node * 8L) + direction;
        if (!cache.TryGetValue(key, out var walkable))
        {
            cache[key] = walkable = Straight(rules, [], ax, ay, bx, by);
        }

        return walkable;
    }

    private static bool Taken(IReadOnlyList<(long X, long Y)> others, long x, long y, long radius)
    {
        foreach (var (ox, oy) in others)
        {
            if (Math.Abs(ox - x) < 2 * radius && Math.Abs(oy - y) < 2 * radius)
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Estreita [low, high] (frações do trecho) às partes em que a coordenada está dentro de (from, to).</summary>
    private static bool Clip(long a, long d, long from, long to, ref (long N, long D) low, ref (long N, long D) high)
    {
        if (d == 0)
        {
            return a > from && a < to;
        }

        var (enter, leave) = d > 0 ? ((N: from - a, D: d), (N: to - a, D: d)) : ((N: a - to, D: -d), (N: a - from, D: -d));
        if (Less(low, enter))
        {
            low = enter;
        }

        if (Less(leave, high))
        {
            high = leave;
        }

        return true;
    }

    private static bool Less((long N, long D) a, (long N, long D) b) => (Int128)a.N * b.D < (Int128)b.N * a.D;

    /// <summary>A superfície passa da linha no ponto <paramref name="t"/> do trecho.</summary>
    private static bool Above(Surface s, long ax, long ay, long az, long dx, long dy, long dz, (long N, long D) t)
    {
        var line = ((Int128)az * t.D) + ((Int128)dz * t.N);
        if (s.Slope == 0)
        {
            return (Int128)s.H0 * t.D > line;
        }

        var (start, step, from, to) = s.Slope == 1 ? (ax, dx, s.X0, s.X1) : (ay, dy, s.Y0, s.Y1);
        var along = ((Int128)(start - from) * t.D) + ((Int128)step * t.N);
        var surface = ((Int128)s.H0 * (to - from) * t.D) + ((s.H1 - s.H0) * along);
        return surface > line * (to - from);
    }
}
