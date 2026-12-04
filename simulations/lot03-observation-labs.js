const input = (id) => Number(document.getElementById(id).value);
const integer = (value) => Math.round(value).toLocaleString('pt-BR');
const decimal = (value, digits = 1) => Number(value).toLocaleString('pt-BR', {
  minimumFractionDigits: digits,
  maximumFractionDigits: digits,
});

const set = (id, value) => {
  document.getElementById(id).textContent = value;
};

const updateAgentPerformance = () => {
  const population = Math.max(0, input('agent-population'));
  const nearby = Math.max(0, input('agent-nearby'));
  const regional = Math.max(0, input('agent-regional'));
  const lod2 = Math.max(0, population - nearby - regional);
  const cost0 = Math.max(0, input('agent-cost-0'));
  const cost1 = Math.max(0, input('agent-cost-1'));
  const cost2 = Math.max(0, input('agent-cost-2'));
  const cost = nearby * cost0 + regional * cost1 + lod2 * cost2;
  const baseline = population * cost0;
  const saving = baseline > 0 ? 100 * (1 - cost / baseline) : 0;
  set('agent-lod2', integer(lod2));
  set('agent-cost', decimal(cost, 2));
  set('agent-saving', `${decimal(saving)}%`);
};

const updateWorldStreaming = () => {
  const side = Math.max(0, input('world-sector'));
  const radius = Math.max(0, Math.floor(input('world-radius')));
  const sectors = (2 * radius + 1) ** 2;
  const areaKm2 = sectors * side ** 2 / 1_000_000;
  set('world-sectors', integer(sectors));
  set('world-area', `${decimal(areaKm2, 3)} km²`);
};

const updateEcosystem = () => {
  const initial = Math.max(0, input('eco-initial'));
  const gain = Math.max(0, input('eco-gain'));
  const deaths = Math.max(0, input('eco-deaths'));
  const capacity = Math.max(0, input('eco-capacity'));
  const hours = Math.max(0, Math.floor(input('eco-hours')));
  let population = initial;
  for (let hour = 0; hour < hours; hour += 1) {
    population = Math.max(0, Math.min(capacity, population + gain - deaths));
  }
  set('eco-net', `${decimal(gain - deaths, 1)}/h`);
  set('eco-result', integer(population));
};

const updateEconomy = () => {
  const initial = Math.max(0, input('money-initial'));
  const faucet = Math.max(0, input('money-faucet'));
  const sink = Math.max(0, input('money-sink'));
  const days = Math.max(0, Math.floor(input('money-days')));
  const result = initial + (faucet - sink) * days;
  const change = initial > 0 ? 100 * (result - initial) / initial : 0;
  set('money-net', `${integer(faucet - sink)}/dia`);
  set('money-result', integer(result));
  set('money-change', `${decimal(change)}%`);
};

const updateAll = () => {
  updateAgentPerformance();
  updateWorldStreaming();
  updateEcosystem();
  updateEconomy();
};

document.querySelectorAll('input').forEach((control) => control.addEventListener('input', updateAll));
updateAll();
