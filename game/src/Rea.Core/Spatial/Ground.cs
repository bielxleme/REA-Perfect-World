using Rea.Core.Rpg;

namespace Rea.Core.Spatial;

/// <summary>
/// LOTE-045-B (EXPERIMENTAL): consultas ao terreno e movimento com gravidade e colisão. Tudo em inteiros; é a única
/// definição da geometria, usada pelo Core e repetida (com os mesmos números) pelo cliente e pelo validador.
/// Corpo = base quadrada de meia-largura <see cref="Physics.Radius"/> com os pés em Z. Entidades vivas são colunas que
/// bloqueiam a passagem e não servem de apoio. O terreno bloqueia onde sua altura sob a base passa de Z + degrau.
/// </summary>
public static class Ground
{
    /// <summary>Maior avanço horizontal avaliado de uma vez. Menor que a largura do corpo: nada é atravessado.</summary>
    public const long SubStep = 250_000;

    public const long MaxHeight = 100 * Motion.Unit;
    public const long MinRadius = 150_000;

    /// <summary>Divisão inteira que arredonda para −∞ (divisor positivo).</summary>
    public static long FloorDiv(long dividend, long divisor)
    {
        var quotient = Math.DivRem(dividend, divisor, out var remainder);
        return remainder < 0 ? quotient - 1 : quotient;
    }

    /// <summary>Altura da superfície na coordenada <paramref name="c"/> do eixo da rampa.</summary>
    public static long At(Surface surface, long c)
    {
        var (from, to) = surface.Slope == 1 ? (surface.X0, surface.X1) : (surface.Y0, surface.Y1);
        return checked(surface.H0 + FloorDiv(checked((surface.H1 - surface.H0) * (c - from)), to - from));
    }

    /// <summary>Maior altura do terreno sob a base de lado 2r centrada em (x, y).</summary>
    public static long Support(Terrain terrain, long x, long y, long r)
    {
        ArgumentNullException.ThrowIfNull(terrain);
        var best = terrain.Base;
        foreach (var s in terrain.Surfaces)
        {
            var (xa, xb, ya, yb) = (Math.Max(x - r, s.X0), Math.Min(x + r, s.X1), Math.Max(y - r, s.Y0), Math.Min(y + r, s.Y1));
            if (xa >= xb || ya >= yb)
            {
                continue;
            }

            var top = s.Slope switch
            {
                1 => Math.Max(At(s, xa), At(s, xb)),
                2 => Math.Max(At(s, ya), At(s, yb)),
                _ => s.H0,
            };
            best = Math.Max(best, top);
        }

        return best;
    }

    /// <summary>
    /// LOTE055-B-R1: a altura do chão sob o centro de um corpo que só se apoia na beira de algo mais alto que o degrau de
    /// descida, e não mais alto que o próprio salto; nulo em qualquer outro apoio. É até onde a rota da viagem pode
    /// descer ao sair de uma quina: andando para fora dela, o corpo já cai ali pelo movimento manual.
    /// </summary>
    internal static long? Below(Terrain terrain, Physics physics, long x, long y)
    {
        var under = Support(terrain, x, y, 1); // a menor base que ainda conta a quina como apoio
        var drop = Support(terrain, x, y, physics.Radius) - under;
        return drop > physics.StepDown && drop <= Leap(physics) ? under : null;
    }

    /// <summary>A altura máxima do salto, pela mesma soma por tick de <see cref="Step"/>.</summary>
    internal static long Leap(Physics physics)
    {
        var ticks = physics.JumpSpeed / physics.Gravity;
        return checked((ticks * physics.JumpSpeed) - (physics.Gravity * ticks * (ticks + 1) / 2));
    }

    /// <summary>Verdadeiro se a rampa passa da inclinação caminhável.</summary>
    public static bool Steep(Surface surface, long maxGradient)
    {
        if (surface.Slope == 0)
        {
            return false;
        }

        var length = surface.Slope == 1 ? surface.X1 - surface.X0 : surface.Y1 - surface.Y0;
        return checked(Math.Abs(surface.H1 - surface.H0) * 1000) > checked(maxGradient * length);
    }

    /// <summary>
    /// O terreno impede a base de ficar em (x, y) com os pés em z: alguma superfície sob ela passa dos pés por mais que o
    /// degrau (ou por qualquer altura, se for uma rampa íngreme demais). Independe do tamanho do passo.
    /// </summary>
    public static bool Blocked(Terrain terrain, Physics physics, long x, long y, long z)
    {
        var r = physics.Radius;
        if (terrain.Base - z > physics.StepUp)
        {
            return true;
        }

        foreach (var s in terrain.Surfaces)
        {
            var (xa, xb, ya, yb) = (Math.Max(x - r, s.X0), Math.Min(x + r, s.X1), Math.Max(y - r, s.Y0), Math.Min(y + r, s.Y1));
            if (xa >= xb || ya >= yb)
            {
                continue;
            }

            var top = s.Slope switch
            {
                1 => Math.Max(At(s, xa), At(s, xb)),
                2 => Math.Max(At(s, ya), At(s, yb)),
                _ => s.H0,
            };
            if (top - z > (Steep(s, physics.MaxGradient) ? 0 : physics.StepUp))
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Posição válida do corpo <paramref name="index"/>: dentro do mundo, sem parede alta nem outra entidade viva.</summary>
    public static bool Free(SpatialRules rules, IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int index, long x, long y, long z)
    {
        var (physics, terrain) = (rules.Physics!, rules.Terrain!);
        if (x < Motion.Edge || x > (rules.Combat.World.Width * Motion.Unit) - Motion.Edge
            || y < Motion.Edge || y > (rules.Combat.World.Height * Motion.Unit) - Motion.Edge
            || Blocked(terrain, physics, x, y, z))
        {
            return false;
        }

        // LOTE-049-A (0.12.0): o corpo de um NPC bloqueia como o de uma entidade viva; sem NPCs, nada muda.
        return !Overlaps(combatants, bodies, index, x, y, physics.Radius) && rules.Lore?.Blocks(x, y, physics.Radius) != true;
    }

    public static bool Overlaps(IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int index, long x, long y, long r)
    {
        for (var j = 0; j < bodies.Count; j++)
        {
            if (j != index && combatants[j].Alive && Math.Abs(bodies[j].X - x) < 2 * r && Math.Abs(bodies[j].Y - y) < 2 * r)
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Um tick do corpo <paramref name="index"/>, contra o estado atual dos outros (a ordem dos índices é a ordem dos ticks).</summary>
    public static Body Step(SpatialRules rules, IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int index)
    {
        var (physics, terrain) = (rules.Physics!, rules.Terrain!);
        var body = bodies[index];
        if (body.Moving && body.Speed != 0)
        {
            body = Walk(rules, combatants, bodies, index, body);
        }

        if (body.Grounded)
        {
            return body;
        }

        var vz = Math.Max(body.Vz - physics.Gravity, -physics.MaxFall);
        var next = checked(body.Z + vz);
        var support = Support(terrain, body.X, body.Y, physics.Radius);
        return next <= support && vz <= 0
            ? body with { Z = support, Vz = 0, Grounded = true }
            : body with { Z = Math.Max(next, support), Vz = vz };
    }

    private static Body Walk(SpatialRules rules, IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int index, Body body)
    {
        var (ux, uy) = Motion.Direction(body.Heading);
        var (dx, restX) = Motion.Split(body.RestX, checked(body.Speed * ux));
        var (dy, restY) = Motion.Split(body.RestY, checked(body.Speed * uy));
        var steps = Math.Max(1, (int)((Math.Max(Math.Abs(dx), Math.Abs(dy)) + SubStep - 1) / SubStep));
        var (x, y, z, vz, grounded) = (body.X, body.Y, body.Z, body.Vz, body.Grounded);
        bool blockedX = false, blockedY = false;
        var radius = rules.Physics!.Radius;
        for (var k = 1; k <= steps && !(blockedX && blockedY); k++)
        {
            var (tx, ty) = (body.X + FloorDiv(dx * k, steps), body.Y + FloorDiv(dy * k, steps));
            if (!blockedX && tx != x)
            {
                var reached = Reach(rules, combatants, bodies, index, x, tx, true, y, z);
                blockedX = reached != tx;
                x = reached;
            }

            if (!blockedY && ty != y)
            {
                var reached = Reach(rules, combatants, bodies, index, y, ty, false, x, z);
                blockedY = reached != ty;
                y = reached;
            }

            var support = Support(rules.Terrain!, x, y, radius);
            if (grounded)
            {
                if (support >= z - rules.Physics.StepDown)
                {
                    z = support;
                }
                else
                {
                    (grounded, vz) = (false, 0);
                }
            }
            else if (support > z)
            {
                z = support;
            }
        }

        return body with { X = x, Y = y, Z = z, Vz = vz, Grounded = grounded, RestX = blockedX ? 0 : restX, RestY = blockedY ? 0 : restY };
    }

    /// <summary>Do ponto livre <paramref name="from"/> até <paramref name="to"/> no eixo; se algo bloqueia, o ponto livre mais distante (bisseção inteira).</summary>
    private static long Reach(SpatialRules rules, IReadOnlyList<Combatant> combatants, IReadOnlyList<Body> bodies, int index, long from, long to, bool alongX, long other, long z)
    {
        bool Free(long at) => alongX
            ? Ground.Free(rules, combatants, bodies, index, at, other, z)
            : Ground.Free(rules, combatants, bodies, index, other, at, z);
        if (Free(to))
        {
            return to;
        }

        var sign = to > from ? 1 : -1;
        long low = 0, high = Math.Abs(to - from);
        while (high - low > 1)
        {
            var middle = (low + high) / 2;
            if (Free(from + (sign * middle)))
            {
                low = middle;
            }
            else
            {
                high = middle;
            }
        }

        return from + (sign * low);
    }
}
