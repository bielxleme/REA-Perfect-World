using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using Rea.Core.Rpg;

namespace Rea.SimLab;

/// <summary>Estatística descritiva exata sobre inteiros de precisão arbitrária (sem ponto flutuante).</summary>
public sealed record Summary(
    long Count,
    BigInteger Min,
    BigInteger P50,
    BigInteger P90,
    BigInteger Max,
    BigInteger Sum,
    (BigInteger Numerator, BigInteger Denominator) Mean,
    (BigInteger Numerator, BigInteger Denominator) Variance)
{
    /// <summary>Nulo para lista vazia. Percentil pelo posto mais próximo: posição ⌈p·n/100⌉ na lista ordenada.</summary>
    public static Summary? Of(IEnumerable<BigInteger> source)
    {
        var values = source.OrderBy(v => v).ToList();
        if (values.Count == 0)
        {
            return null;
        }

        var n = (BigInteger)values.Count;
        BigInteger sum = 0, squares = 0;
        foreach (var value in values)
        {
            sum += value;
            squares += value * value;
        }

        return new Summary(values.Count, values[0], Rank(values, 50), Rank(values, 90), values[^1], sum,
            Exact.Reduce(sum, n), Exact.Reduce((n * squares) - (sum * sum), n * n));
    }

    public static BigInteger Rank(IReadOnlyList<BigInteger> sorted, int percent) =>
        sorted[(int)Exact.Ceiling((BigInteger)percent * sorted.Count, 100) - 1];
}

/// <summary>Monta o relatório <c>rea.simlab.report 0.1.0</c>, canônico e reproduzível byte a byte.</summary>
public static class ReportWriter
{
    public const string Contract = "rea.simlab.report";
    public const string Version = "0.1.0";
    public const string Notice = "EXPERIMENTAL. Synthetic data only. No fidelity to Perfect World is claimed; indicators flag cases to investigate and are not a balance verdict.";
    public const int HistogramBins = 10;

    public static byte[] Write(Experiment experiment, IReadOnlyList<RunRecord> records, IReadOnlyList<long[]> buckets, (int Replayed, int Mismatches) verification)
    {
        ArgumentNullException.ThrowIfNull(experiment);
        ArgumentNullException.ThrowIfNull(records);
        ArgumentNullException.ThrowIfNull(buckets);
        if (records.Count != experiment.Total || buckets.Count != experiment.Variants.Count)
        {
            throw new ArgumentException("the report needs every run of every variant", nameof(records));
        }

        var analyses = experiment.Variants.Select(v => Analysis.Of(experiment, v)).ToList();
        var metrics = experiment.Variants.Select(v => Metrics.Of(experiment, v, records.Where(r => r.Variant == v.Index).ToList(), buckets[v.Index])).ToList();
        void Body(Utf8JsonWriter w)
        {
            w.WriteBoolean("synthetic", true);
            w.WriteString("notice", Notice);
            w.WriteString("lab", Lab.LabVersion);
            w.WriteStartObject("experiment");
            w.WriteString("id", experiment.Id);
            w.WriteString("sha256", experiment.Sha256);
            w.WriteNumber("seed", experiment.Seed);
            w.WriteNumber("runs", experiment.Runs);
            w.WriteNumber("maxTicks", experiment.MaxTicks);
            w.WriteStartObject("policy");
            w.WriteString("id", ExperimentCodec.PolicyId);
            w.WriteString("version", ExperimentCodec.PolicyVersion);
            w.WriteEndObject();
            w.WriteEndObject();
            w.WriteStartArray("variants");
            foreach (var variant in experiment.Variants)
            {
                w.WriteStartObject();
                w.WriteNumber("index", variant.Index);
                w.WriteString("label", variant.Label);
                w.WriteString("formulas", variant.Formulas.Id);
                w.WriteString("version", variant.Formulas.Version);
                w.WriteString("status", variant.Formulas.Status);
                w.WriteStartObject("parameters");
                foreach (var (name, value) in variant.Parameters)
                {
                    w.WriteNumber(name, value);
                }

                w.WriteEndObject();
                Nullable(w, "parametersSha256", variant.ParametersSha256);
                w.WriteEndObject();
            }

            w.WriteEndArray();
            w.WriteStartArray("analysis");
            foreach (var analysis in analyses)
            {
                analysis.Write(w);
            }

            w.WriteEndArray();
            w.WriteStartArray("metrics");
            foreach (var metric in metrics)
            {
                metric.Write(w);
            }

            w.WriteEndArray();
            w.WriteStartArray("divergences");
            for (var v = 1; v < metrics.Count; v++)
            {
                Divergence(w, experiment, records, metrics[0], metrics[v], analyses[0], analyses[v]);
            }

            w.WriteEndArray();
            w.WriteStartArray("indicators");
            foreach (var metric in metrics)
            {
                Flags(w, experiment.Indicators, metric, records);
            }

            w.WriteEndArray();
            w.WriteStartObject("verification");
            w.WriteNumber("replayed", verification.Replayed);
            w.WriteNumber("mismatches", verification.Mismatches);
            w.WriteEndObject();
            w.WriteStartArray("runs");
            foreach (var record in records)
            {
                Record(w, record);
            }

            w.WriteEndArray();
        }

        var hash = Convert.ToHexStringLower(SHA256.HashData(ScenarioWriter.Json(w =>
        {
            w.WriteStartObject();
            Body(w);
            w.WriteEndObject();
        })));
        return ScenarioWriter.Json(w =>
        {
            w.WriteStartObject();
            w.WriteString("contract", Contract);
            w.WriteString("version", Version);
            w.WriteString("status", "complete");
            Body(w);
            w.WriteString("sha256", hash);
            w.WriteEndObject();
        });
    }

    public static void Record(Utf8JsonWriter w, RunRecord r)
    {
        w.WriteStartObject();
        w.WriteNumber("variant", r.Variant);
        w.WriteNumber("run", r.Run);
        w.WriteNumber("seed", r.Seed);
        w.WriteString("outcome", r.Outcome);
        Nullable(w, "error", r.Error);
        w.WriteNumber("ticks", r.Ticks);
        w.WriteNumber("hits", r.Hits);
        w.WriteString("damage", Exact.Text(r.Damage));
        w.WriteNumber("minHit", r.MinHit);
        w.WriteNumber("maxHit", r.MaxHit);
        w.WriteNumber("defeats", r.Defeats);
        w.WriteNumber("oneShots", r.OneShots);
        w.WriteNumber("casts", r.Casts);
        w.WriteString("healed", Exact.Text(r.Healed));
        w.WriteString("experience", Exact.Text(r.Experience));
        w.WriteString("levels", Exact.Text(r.Levels));
        if (r.FirstLevelTick is { } first)
        {
            w.WriteNumber("firstLevelTick", first);
        }
        else
        {
            w.WriteNull("firstLevelTick");
        }

        w.WriteString("maxValue", Exact.Text(r.MaxValue));
        w.WriteString("commands", r.Commands);
        Nullable(w, "result", r.Result);
        w.WriteEndObject();
    }

    public static long Permille(long count, long total) => total == 0 ? 0 : (long)Exact.RoundHalfUp((BigInteger)count * 1000, total);

    internal static void Nullable(Utf8JsonWriter w, string name, string? value)
    {
        if (value is null)
        {
            w.WriteNull(name);
        }
        else
        {
            w.WriteString(name, value);
        }
    }

    internal static void Rational(Utf8JsonWriter w, string name, (BigInteger Numerator, BigInteger Denominator) value)
    {
        w.WriteStartObject(name);
        w.WriteString("numerator", Exact.Text(value.Numerator));
        w.WriteString("denominator", Exact.Text(value.Denominator));
        w.WriteString("decimal", Exact.Decimal(value.Numerator, value.Denominator));
        w.WriteEndObject();
    }

    internal static void SummaryObject(Utf8JsonWriter w, string name, Summary? s)
    {
        if (s is null)
        {
            w.WriteNull(name);
            return;
        }

        w.WriteStartObject(name);
        w.WriteNumber("count", s.Count);
        w.WriteString("min", Exact.Text(s.Min));
        w.WriteString("p50", Exact.Text(s.P50));
        w.WriteString("p90", Exact.Text(s.P90));
        w.WriteString("max", Exact.Text(s.Max));
        w.WriteString("sum", Exact.Text(s.Sum));
        Rational(w, "mean", s.Mean);
        Rational(w, "variance", s.Variance);
        w.WriteEndObject();
    }

    private static void Divergence(Utf8JsonWriter w, Experiment experiment, IReadOnlyList<RunRecord> records,
        Metrics baseline, Metrics variant, Analysis baseAnalysis, Analysis analysis)
    {
        var differs = 0L;
        for (var run = 0; run < experiment.Runs; run++)
        {
            if (records[(baseline.Variant * experiment.Runs) + run].Outcome != records[(variant.Variant * experiment.Runs) + run].Outcome)
            {
                differs++;
            }
        }

        w.WriteStartObject();
        w.WriteNumber("variant", variant.Variant);
        w.WriteNumber("baseline", baseline.Variant);
        w.WriteNumber("outcomeDiffers", differs);
        w.WriteNumber("outcomeDiffersPermille", Permille(differs, experiment.Runs));
        w.WriteNumber("characterWinPermilleDelta", variant.CharacterWinPermille - baseline.CharacterWinPermille);
        var (a, b) = (variant.Ticks.Mean, baseline.Ticks.Mean);
        Rational(w, "meanTicksDelta", Exact.Reduce((a.Numerator * b.Denominator) - (b.Numerator * a.Denominator), a.Denominator * b.Denominator));
        var (x, y) = (analysis.AttackMean, baseAnalysis.AttackMean);
        if (x is { } p && y is { } q)
        {
            Rational(w, "expectedAttackDelta", Exact.Reduce((p.Numerator * q.Denominator) - (q.Numerator * p.Denominator), p.Denominator * q.Denominator));
        }
        else
        {
            w.WriteNull("expectedAttackDelta");
        }

        w.WriteEndObject();
        variant.DivergencePermille = Permille(differs, experiment.Runs);
    }

    private static void Flags(Utf8JsonWriter w, Indicators limits, Metrics m, IReadOnlyList<RunRecord> records)
    {
        void Flag(string indicator, long value, long? minimum, long? maximum)
        {
            var flagged = (minimum is { } low && value < low) || (maximum is { } high && value > high);
            w.WriteStartObject();
            w.WriteString("indicator", indicator);
            w.WriteNumber("variant", m.Variant);
            w.WriteNumber("value", value);
            if (minimum is { } min)
            {
                w.WriteNumber("min", min);
            }
            else
            {
                w.WriteNull("min");
            }

            if (maximum is { } max)
            {
                w.WriteNumber("max", max);
            }
            else
            {
                w.WriteNull("max");
            }

            w.WriteString("state", flagged ? "FLAGGED" : "OK");
            w.WriteEndObject();
        }

        Flag("characterWinPermille", m.CharacterWinPermille, limits.CharacterWinMin, limits.CharacterWinMax);
        Flag("timeoutPermille", m.TimeoutPermille, null, limits.TimeoutMax);
        Flag("oneShotPermille", m.OneShotPermille, null, limits.OneShotMax);
        Flag("hitSpread", m.HitSpread, null, limits.HitSpreadMax);
        Flag("headroomBits", m.HeadroomBits, limits.HeadroomBitsMin, null);
        Flag("rejected", m.Rejected, null, limits.RejectedMax);
        if (m.Variant > 0)
        {
            Flag("divergencePermille", m.DivergencePermille, null, limits.DivergenceMax);
        }
    }
}

/// <summary>Métricas agregadas de uma variante, todas recalculáveis a partir dos registros das rodadas.</summary>
public sealed class Metrics
{
    public int Variant { get; private init; }

    public long CharacterWinPermille { get; private init; }

    public long TimeoutPermille { get; private init; }

    public long OneShotPermille { get; private init; }

    public long HitSpread { get; private init; }

    public long HeadroomBits { get; private init; }

    public long Rejected { get; private init; }

    public long DivergencePermille { get; set; }

    public Summary Ticks { get; private init; } = null!;

    private Action<Utf8JsonWriter> _write = _ => { };

    public static Metrics Of(Experiment experiment, Variant variant, IReadOnlyList<RunRecord> runs, long[] buckets)
    {
        var count = (long)runs.Count;
        long Outcome(string name) => runs.LongCount(r => r.Outcome == name);
        var (character, creature, timeout, rejected) = (Outcome("character"), Outcome("creature"), Outcome("timeout"), Outcome("rejected"));
        var hits = runs.Sum(r => r.Hits);
        var withHits = runs.Where(r => r.Hits > 0).ToList();
        var minHit = withHits.Count == 0 ? 0 : withHits.Min(r => r.MinHit);
        var maxHit = runs.Count == 0 ? 0 : runs.Max(r => r.MaxHit);
        var defeats = runs.Sum(r => r.Defeats);
        var oneShots = runs.Sum(r => r.OneShots);
        var damage = runs.Aggregate(BigInteger.Zero, (s, r) => s + r.Damage);
        var maxValue = runs.Count == 0 ? BigInteger.Zero : runs.Max(r => r.MaxValue);
        var ticks = Summary.Of(runs.Select(r => (BigInteger)r.Ticks))!;
        var width = (long)Exact.Ceiling(experiment.MaxTicks + 1, ReportWriter.HistogramBins);
        var histogram = new long[ReportWriter.HistogramBins];
        foreach (var run in runs)
        {
            histogram[Math.Min(ReportWriter.HistogramBins - 1, run.Ticks / width)]++;
        }

        var metrics = new Metrics
        {
            Variant = variant.Index,
            CharacterWinPermille = ReportWriter.Permille(character, count),
            TimeoutPermille = ReportWriter.Permille(timeout, count),
            OneShotPermille = ReportWriter.Permille(oneShots, defeats),
            HitSpread = minHit == 0 ? 0 : maxHit / minHit,
            HeadroomBits = Exact.Headroom(maxValue),
            Rejected = rejected,
            Ticks = ticks,
        };
        metrics._write = w =>
        {
            w.WriteStartObject();
            w.WriteNumber("variant", variant.Index);
            w.WriteNumber("runs", count);
            w.WriteStartObject("outcomes");
            w.WriteNumber("character", character);
            w.WriteNumber("creature", creature);
            w.WriteNumber("timeout", timeout);
            w.WriteNumber("rejected", rejected);
            w.WriteEndObject();
            w.WriteNumber("characterWinPermille", metrics.CharacterWinPermille);
            w.WriteNumber("timeoutPermille", metrics.TimeoutPermille);
            ReportWriter.SummaryObject(w, "ticks", ticks);
            w.WriteStartObject("tickHistogram");
            w.WriteNumber("width", width);
            w.WriteStartArray("counts");
            foreach (var bin in histogram)
            {
                w.WriteNumberValue(bin);
            }

            w.WriteEndArray();
            w.WriteEndObject();
            ReportWriter.SummaryObject(w, "damage", Summary.Of(runs.Select(r => r.Damage)));
            w.WriteNumber("hits", hits);
            if (hits > 0)
            {
                ReportWriter.Rational(w, "hitMean", Exact.Reduce(damage, hits));
            }
            else
            {
                w.WriteNull("hitMean");
            }

            w.WriteNumber("minHit", minHit);
            w.WriteNumber("maxHit", maxHit);
            w.WriteNumber("hitSpread", metrics.HitSpread);
            w.WriteStartArray("hitBuckets");
            foreach (var bucket in buckets)
            {
                w.WriteNumberValue(bucket);
            }

            w.WriteEndArray();
            w.WriteNumber("defeats", defeats);
            w.WriteNumber("oneShots", oneShots);
            w.WriteNumber("oneShotPermille", metrics.OneShotPermille);
            w.WriteNumber("casts", runs.Sum(r => r.Casts));
            w.WriteString("healed", Exact.Text(runs.Aggregate(BigInteger.Zero, (s, r) => s + r.Healed)));
            ReportWriter.SummaryObject(w, "experience", Summary.Of(runs.Select(r => r.Experience)));
            ReportWriter.SummaryObject(w, "levels", Summary.Of(runs.Select(r => r.Levels)));
            ReportWriter.SummaryObject(w, "firstLevelTick", Summary.Of(runs.Where(r => r.FirstLevelTick is not null).Select(r => (BigInteger)r.FirstLevelTick!.Value)));
            w.WriteString("maxValue", Exact.Text(maxValue));
            w.WriteNumber("headroomBits", metrics.HeadroomBits);
            w.WriteEndObject();
        };
        return metrics;
    }

    public void Write(Utf8JsonWriter writer) => _write(writer);
}

/// <summary>
/// Análises exatas de uma variante, sem sorteio: atributos e equipamentos por nível, progressão de XP,
/// limites numéricos (Int64 e 1000 dígitos do contrato) e distribuição exata do dano por sorteio.
/// </summary>
public sealed class Analysis
{
    /// <summary>Limite de busca dos limites numéricos: 2^4096.</summary>
    public const int SearchBits = 4096;

    /// <summary>Maior XP representável no contrato: 1000 dígitos decimais.</summary>
    public static readonly BigInteger MaxContractExperience = BigInteger.Pow(10, 1000) - 1;

    public (BigInteger Numerator, BigInteger Denominator)? AttackMean { get; private init; }

    private Action<Utf8JsonWriter> _write = _ => { };

    public void Write(Utf8JsonWriter writer) => _write(writer);

    public static Analysis Of(Experiment experiment, Variant variant)
    {
        var f = variant.Formulas;
        var spec = experiment.Analysis;
        var (rules, state) = Battle.Start(experiment.Template, new SyntheticBasicV1());
        rules = rules with { Formulas = f };
        var attacker = state.Combatants.Single(c => c.Id == spec.Attacker);
        var defender = state.Combatants.Single(c => c.Id == spec.Defender);
        var attackerLevel = f.LevelFor(attacker.Experience);
        var defenderLevel = f.LevelFor(defender.Experience);

        var checkedLevels = new SortedSet<BigInteger>();
        foreach (var level in spec.Levels)
        {
            checkedLevels.Add(level);
        }

        for (var level = 1; level <= spec.ProgressionMaxLevel + 1; level++)
        {
            checkedLevels.Add(level);
        }

        var maxInt64 = Search(level => Fits(Stats(rules, attacker, level, equipped: true)));
        var maxDigits = Search(level => f.ExperienceForLevel(level) <= MaxContractExperience);
        foreach (var limit in new[] { maxInt64, maxDigits })
        {
            if (limit is { } l && l >= 1)
            {
                checkedLevels.Add(l);
                checkedLevels.Add(l + 1);
            }
        }

        var failures = checkedLevels.Count(level => !RoundTrip(f, level));

        var attackRows = new List<DamageRow>();
        var attackerStats = Stats(rules, attacker, attackerLevel, equipped: true);
        var defenderStats = Stats(rules, defender, defenderLevel, equipped: true);
        attackRows.Add(Damage(f, spec.Attacker, spec.Defender, null, Battle.AttackPower, attackerStats, defenderStats));
        foreach (var skillId in attacker.Skills)
        {
            var skill = rules.Skills[skillId];
            if (skill.Kind == SkillKind.Damage)
            {
                attackRows.Add(Damage(f, spec.Attacker, spec.Defender, skill.Id, skill.Power, attackerStats, defenderStats));
            }
        }

        attackRows.Add(Damage(f, spec.Defender, spec.Attacker, null, Battle.AttackPower, defenderStats, attackerStats));

        var analysis = new Analysis { AttackMean = attackRows[0].Mean };
        analysis._write = w =>
        {
            w.WriteStartObject();
            w.WriteNumber("variant", variant.Index);
            w.WriteString("attacker", spec.Attacker);
            w.WriteString("defender", spec.Defender);
            w.WriteStartArray("levels");
            foreach (var level in spec.Levels)
            {
                w.WriteStartObject();
                w.WriteString("level", Exact.Text(level));
                w.WriteString("experience", Exact.Text(f.ExperienceForLevel(level)));
                StatsObject(w, "bare", Stats(rules, attacker, level, equipped: false));
                StatsObject(w, "equipped", Stats(rules, attacker, level, equipped: true));
                w.WriteEndObject();
            }

            w.WriteEndArray();
            w.WriteStartArray("progression");
            for (var level = 1; level <= spec.ProgressionMaxLevel; level++)
            {
                var experience = f.ExperienceForLevel(level);
                var next = f.ExperienceForLevel(level + 1) - experience;
                var reward = f.Reward(defender.Reward, defenderLevel, level);
                w.WriteStartObject();
                w.WriteString("level", Exact.Text(level));
                w.WriteString("experience", Exact.Text(experience));
                w.WriteString("next", Exact.Text(next));
                w.WriteString("reward", Exact.Text(reward));
                ReportWriter.Nullable(w, "kills", reward.Sign > 0 ? Exact.Text(Exact.Ceiling(next, reward)) : null);
                w.WriteEndObject();
            }

            w.WriteEndArray();
            w.WriteStartObject("limits");
            ReportWriter.Nullable(w, "maxLevelInt64", maxInt64 is { } a ? Exact.Text(a) : null);
            ReportWriter.Nullable(w, "maxLevelContractExperience", maxDigits is { } b ? Exact.Text(b) : null);
            w.WriteNumber("searchBits", SearchBits);
            w.WriteNumber("roundTripChecked", checkedLevels.Count);
            w.WriteNumber("roundTripFailures", failures);
            w.WriteEndObject();
            w.WriteStartArray("expectedDamage");
            foreach (var row in attackRows)
            {
                row.Write(w);
            }

            w.WriteEndArray();
            w.WriteEndObject();
        };
        return analysis;
    }

    /// <summary>
    /// Maior nível L ≥ 1 em [1, 2^SearchBits] com <paramref name="holds"/>(L), supondo propriedade monótona
    /// (vale para os conjuntos atuais: coeficientes não negativos). Nulo se vale em todo o intervalo; 0 se nem no nível 1.
    /// </summary>
    public static BigInteger? Search(Func<BigInteger, bool> holds)
    {
        ArgumentNullException.ThrowIfNull(holds);
        if (!holds(1))
        {
            return 0;
        }

        BigInteger low = 1, high = 2;
        while (holds(high))
        {
            low = high;
            if (high.GetBitLength() > SearchBits)
            {
                return null;
            }

            high <<= 1;
        }

        while (high - low > 1)
        {
            var middle = (low + high) >> 1;
            if (holds(middle))
            {
                low = middle;
            }
            else
            {
                high = middle;
            }
        }

        return low;
    }

    /// <summary>XP(L) é o limiar exato do nível L: LevelFor(XP(L)) = L e LevelFor(XP(L) − 1) = L − 1.</summary>
    public static bool RoundTrip(IFormulaSet formulas, BigInteger level)
    {
        ArgumentNullException.ThrowIfNull(formulas);
        var experience = formulas.ExperienceForLevel(level);
        return formulas.LevelFor(experience) == level && (level == 1 || formulas.LevelFor(experience - 1) == level - 1);
    }

    /// <summary>Valores brutos (sem conversão para Int64) da entidade no nível dado; equipada: um item por slot do inventário, se o nível permitir.</summary>
    public static (BigInteger MaxHealth, BigInteger MaxEnergy, BigInteger Attack, BigInteger Defense, IReadOnlyList<string> Items, bool Overflow) Stats(
        Rules rules, Combatant entity, BigInteger level, bool equipped)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(entity);
        var items = new List<string>();
        var attributes = entity.Base;
        long weapon = 0, armor = 0;
        var overflow = false;
        if (equipped)
        {
            foreach (var slot in new[] { Slot.Weapon, Slot.Armor, Slot.Accessory })
            {
                var item = entity.Inventory.Select(i => rules.Items[i]).FirstOrDefault(i => i.Slot == slot && level >= i.RequiredLevel);
                if (item is null)
                {
                    continue;
                }

                items.Add(item.Id);
                try
                {
                    attributes = attributes.Plus(item.Effects, "/analysis");
                    weapon = Numeric.Add(weapon, item.Effects.Attack, "/analysis");
                    armor = Numeric.Add(armor, item.Effects.Defense, "/analysis");
                }
                catch (RpgViolation)
                {
                    overflow = true;
                }
            }
        }

        var f = rules.Formulas;
        return (f.MaxHealth(level, attributes), f.MaxEnergy(level, attributes), f.Attack(level, attributes, weapon), f.Defense(level, attributes, armor), items, overflow);
    }

    private static bool Fits((BigInteger MaxHealth, BigInteger MaxEnergy, BigInteger Attack, BigInteger Defense, IReadOnlyList<string> Items, bool Overflow) s) =>
        !s.Overflow && new[] { s.MaxHealth, s.MaxEnergy, s.Attack, s.Defense }.All(v => v >= long.MinValue && v <= long.MaxValue);

    private static void StatsObject(Utf8JsonWriter w, string name, (BigInteger MaxHealth, BigInteger MaxEnergy, BigInteger Attack, BigInteger Defense, IReadOnlyList<string> Items, bool Overflow) s)
    {
        w.WriteStartObject(name);
        w.WriteStartArray("items");
        foreach (var item in s.Items)
        {
            w.WriteStringValue(item);
        }

        w.WriteEndArray();
        w.WriteString("maxHealth", Exact.Text(s.MaxHealth));
        w.WriteString("maxEnergy", Exact.Text(s.MaxEnergy));
        w.WriteString("attack", Exact.Text(s.Attack));
        w.WriteString("defense", Exact.Text(s.Defense));
        w.WriteBoolean("fitsInt64", Fits(s));
        w.WriteEndObject();
    }

    private static DamageRow Damage(IFormulaSet f, string from, string to, string? skill, long power,
        (BigInteger MaxHealth, BigInteger MaxEnergy, BigInteger Attack, BigInteger Defense, IReadOnlyList<string> Items, bool Overflow) attacker,
        (BigInteger MaxHealth, BigInteger MaxEnergy, BigInteger Attack, BigInteger Defense, IReadOnlyList<string> Items, bool Overflow) defender)
    {
        BigInteger sum = 0, min = 0, max = 0;
        for (var roll = 0; roll < f.RollRange; roll++)
        {
            var amount = f.Damage(attacker.Attack, defender.Defense, power, roll);
            sum += amount;
            min = roll == 0 ? amount : BigInteger.Min(min, amount);
            max = BigInteger.Max(max, amount);
        }

        return new DamageRow(from, to, skill, power, min, max, Exact.Reduce(sum, f.RollRange), defender.MaxHealth);
    }

    private sealed record DamageRow(string From, string To, string? Skill, long Power, BigInteger Min, BigInteger Max,
        (BigInteger Numerator, BigInteger Denominator) Mean, BigInteger TargetHealth)
    {
        public void Write(Utf8JsonWriter w)
        {
            w.WriteStartObject();
            w.WriteString("from", From);
            w.WriteString("to", To);
            ReportWriter.Nullable(w, "skill", Skill);
            w.WriteNumber("power", Power);
            w.WriteString("min", Exact.Text(Min));
            w.WriteString("max", Exact.Text(Max));
            ReportWriter.Rational(w, "mean", Mean);
            w.WriteString("targetHealth", Exact.Text(TargetHealth));
            w.WriteString("hitsMin", Exact.Text(Exact.Ceiling(TargetHealth, Max)));
            w.WriteString("hitsMax", Exact.Text(Exact.Ceiling(TargetHealth, Min)));
            w.WriteEndObject();
        }
    }
}
