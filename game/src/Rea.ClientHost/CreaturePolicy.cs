using Rea.Contracts;
using Rea.Core.Rpg;
using Rea.Core.Spatial;

/// <summary>
/// Política sintética das criaturas no espaço contínuo (demonstração, não é regra do jogo). Só emite comandos, que o
/// Core valida e a sessão registra: reproduzir não precisa dela. Decidir, vagar e atacar têm cadências próprias; a do
/// ataque é o intervalo do Core. Sem perseguição nem rota: isso não é do LOTE-045-A.
/// </summary>
internal static class CreaturePolicy
{
    /// <summary>Uma decisão a cada 0,5 s, defasada por criatura.</summary>
    private const int ThinkTicks = 15;

    /// <summary>Sem ninguém ao alcance, alterna 2 s andando e 2 s parada.</summary>
    private const int WanderTicks = 60;

    private const int Stagger = 7;

    /// <summary>Teto de comandos de uma criatura em um tick: parar, mirar e atacar.</summary>
    public const int MaxCommands = 3;

    public static void Act(SpatialSession session, Action<RpgCommand> apply)
    {
        for (var i = 0; i < session.State.Combatants.Count; i++)
        {
            var (tick, creature, body) = (session.State.Tick, session.State.Combatants[i], session.State.Bodies[i]);
            var phase = tick + ((long)Stagger * i);
            if (creature.Kind != Kind.Creature || !creature.Alive || phase % ThinkTicks != 0)
            {
                continue;
            }

            var prey = Nearest(session.State, body);
            if (prey >= 0 && Field.Reaches(session.Rules.Settings, body, session.State.Bodies[prey], Battle.AttackRange))
            {
                var id = session.State.Combatants[prey].Id;
                if (body.Moving)
                {
                    apply(new Stop(creature.Id));
                }

                if (creature.Target != id)
                {
                    apply(new SelectTarget(creature.Id, id));
                }

                if (tick >= body.ReadyAt)
                {
                    apply(new Attack(creature.Id));
                }
            }
            else if (phase % WanderTicks == 0)
            {
                apply(body.Moving ? new Stop(creature.Id) : new Roam(creature.Id));
            }
        }
    }

    private static int Nearest(SpatialState state, Body from)
    {
        var best = -1;
        for (var i = 0; i < state.Combatants.Count; i++)
        {
            if (state.Combatants[i] is { Kind: Kind.Character, Alive: true }
                && (best < 0 || Field.SquaredDistance(from, state.Bodies[i]) < Field.SquaredDistance(from, state.Bodies[best])))
            {
                best = i;
            }
        }

        return best;
    }
}
