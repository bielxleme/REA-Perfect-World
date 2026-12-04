(() => {
  'use strict';

  const format = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
  const byId = (id) => document.getElementById(id);
  const value = (id) => Number(byId(id).value);
  const put = (id, text) => { byId(id).textContent = text; };
  const defaults = {
    equipment: { level: 100, rarity: '1.25', upgrade: 7, exponent: 0.65, share: 70 },
    skill: { mastery: 100, attack: 1000, intelligence: 200 },
    resource: { strength: 100, agility: 100, intelligence: 100, vitality: 100, cost: 100, interval: 3 },
  };

  const updateEquipment = () => {
    const level = value('equipment-level');
    const rarity = value('equipment-rarity');
    const upgrade = value('equipment-upgrade');
    const exponent = value('equipment-exponent');
    const share = value('equipment-share');
    const base = 100 * (1 + level / 10) ** exponent;
    const multiplier = 1 + 0.05 * upgrade;
    const total = base * rarity * multiplier;
    const offense = total * share / 100;
    const complementary = total - offense;
    put('equipment-level-value', format.format(level));
    put('equipment-upgrade-value', format.format(upgrade));
    put('equipment-exponent-value', exponent.toFixed(2).replace('.', ','));
    put('equipment-share-value', `${format.format(share)}%`);
    put('equipment-base', format.format(Math.round(base)));
    put('equipment-multiplier', `${multiplier.toFixed(2).replace('.', ',')}×`);
    put('equipment-total', format.format(Math.round(total)));
    put('equipment-distribution', `${format.format(Math.round(offense))} / ${format.format(Math.round(complementary))}`);
  };

  const updateSkill = () => {
    const mastery = value('skill-mastery');
    const attack = value('skill-attack');
    const intelligence = value('skill-intelligence');
    const multiplier = 1 + 0.6 * mastery / (mastery + 100);
    const damage = (500 + 0.935923076923 * attack) * multiplier;
    const cooldown = 10 * (1 - 0.4724 * mastery / (mastery + 100));
    const energy = 100 * (1 - 0.342 * intelligence / (intelligence + 200));
    const dps = damage / cooldown;
    put('skill-mastery-value', format.format(mastery));
    put('skill-attack-value', format.format(attack));
    put('skill-intelligence-value', format.format(intelligence));
    put('skill-multiplier', `${multiplier.toFixed(2).replace('.', ',')}×`);
    put('skill-damage', format.format(damage));
    put('skill-cooldown', `${format.format(cooldown)} s`);
    put('skill-energy', format.format(energy));
    put('skill-dps', format.format(dps));
  };

  const updateResource = () => {
    const strength = value('resource-strength');
    const agility = value('resource-agility');
    const intelligence = value('resource-intelligence');
    const vitality = value('resource-vitality');
    const cost = value('resource-cost');
    const interval = value('resource-interval');
    const hp = 500 + 20 * vitality;
    const ep = 400 + 10 * intelligence;
    const sp = 200 + 2 * strength + 2 * vitality;
    const regen = 5 + 10 * agility / (agility + 100);
    const consumption = cost * (1 - 0.2 * agility / (agility + 100));
    const net = consumption / interval - regen;
    const autonomy = net > 0 ? ep / net : Infinity;
    put('resource-strength-value', format.format(strength));
    put('resource-agility-value', format.format(agility));
    put('resource-intelligence-value', format.format(intelligence));
    put('resource-vitality-value', format.format(vitality));
    put('resource-cost-value', `${format.format(cost)} EP`);
    put('resource-interval-value', `${format.format(interval)} s`);
    put('resource-pools', `${format.format(hp)} / ${format.format(ep)} / ${format.format(sp)}`);
    put('resource-regen', `${format.format(regen)} EP/s`);
    put('resource-consumption', `${format.format(consumption)} EP`);
    put('resource-net', `${format.format(net)} EP/s`);
    put('resource-autonomy', autonomy === Infinity ? 'sustentável' : `${format.format(autonomy)} s`);
  };

  const restore = (group) => {
    for (const [name, defaultValue] of Object.entries(defaults[group])) {
      const element = byId(`${group === 'resource' ? 'resource' : group}-${name}`);
      if (element) element.value = defaultValue;
    }
    if (group === 'equipment') updateEquipment();
    if (group === 'skill') updateSkill();
    if (group === 'resource') updateResource();
  };

  ['equipment-level', 'equipment-rarity', 'equipment-upgrade', 'equipment-exponent', 'equipment-share'].forEach((id) => byId(id).addEventListener('input', updateEquipment));
  ['skill-mastery', 'skill-attack', 'skill-intelligence'].forEach((id) => byId(id).addEventListener('input', updateSkill));
  ['resource-strength', 'resource-agility', 'resource-intelligence', 'resource-vitality', 'resource-cost', 'resource-interval'].forEach((id) => byId(id).addEventListener('input', updateResource));
  document.querySelectorAll('[data-reset]').forEach((button) => button.addEventListener('click', () => restore(button.dataset.reset)));
  updateEquipment();
  updateSkill();
  updateResource();
})();

