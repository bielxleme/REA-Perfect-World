(() => {
  const $ = (id) => document.getElementById(id);
  const profiles = {
    training: { xp: 0, durability: 0 }, duel: { xp: 0, durability: 0 }, exploration: { xp: 1, durability: 3 },
    creatures: { xp: 2, durability: 5 }, expedition: { xp: 3, durability: 8 }, highrisk: { xp: 5, durability: 12 }, arena: { xp: 0, durability: 0 },
  };
  const recoveryProfiles = { basic: [25, 15, 0], specialized: [50, 35, 0], camp: [70, 50, 0], center: [100, 100, 0] };
  const number = (value) => new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(value);
  const updateLabels = () => {
    $('levelValue').value = $('level').value; $('progressValue').value = `${$('progress').value}%`; $('durabilityValue').value = `${$('durability').value}%`;
    $('vitalityValue').value = $('vitality').value; $('baseTimeValue').value = $('baseTime').value; $('bonusValue').value = `${$('bonus').value}%`; $('scaleValue').value = $('scale').value;
    $('referenceValue').value = number(Number($('reference').value)); $('repairDurabilityValue').value = `${$('repairDurability').value}%`; $('repairCoefficientValue').value = `${$('repairCoefficient').value}%`; $('discountValue').value = `${$('discount').value}%`;
  };
  const update = () => {
    updateLabels();
    const level = Number($('level').value), progress = Number($('progress').value) / 100, profile = profiles[$('activity').value];
    const requiredXp = 100 * level ** 1.65, currentXp = requiredXp * progress, assistanceFactor = $('assistance').checked ? 0.5 : 1;
    const lostXp = Math.min(currentXp, profile.xp / 100 * requiredXp) * assistanceFactor;
    $('xpLost').textContent = number(lostXp); $('xpRemaining').textContent = number(currentXp - lostXp); $('levelAfter').textContent = level;
    $('durabilityAfter').textContent = `${Math.max(0, Number($('durability').value) - profile.durability)}%`;
    const base = Number($('baseTime').value), bonus = Number($('bonus').value) / 100, vitality = Number($('vitality').value), scale = Number($('scale').value);
    $('window').textContent = `${(base * (1 + bonus * vitality / (vitality + scale))).toFixed(1)} s`; $('windowLimit').textContent = `${(base * (1 + bonus)).toFixed(1)} s`;
    const reference = Number($('reference').value), durability = Number($('repairDurability').value), coefficient = Number($('repairCoefficient').value) / 100, discount = Number($('discount').value) / 100;
    $('repairCost').textContent = number(reference * coefficient * (100 - durability) / 100 * (1 - discount)); $('repairAmount').textContent = `${100 - durability}%`;
    const [hp, ep, ip] = recoveryProfiles[$('recoveryProfile').value]; $('hpRecovery').textContent = `${hp}%`; $('epRecovery').textContent = `${ep}%`; $('ipRecovery').textContent = `${ip}%`;
  };
  document.querySelectorAll('input, select').forEach((element) => element.addEventListener('input', update));
  $('reset').addEventListener('click', () => { [['level',100],['progress',45],['activity','creatures'],['durability',90],['vitality',200],['baseTime',30],['bonus',100],['scale',200],['reference',50000],['repairDurability',75],['repairCoefficient',10],['discount',0],['recoveryProfile','basic']].forEach(([id, value]) => { $(id).value = value; }); $('assistance').checked = false; update(); });
  update();
})();
