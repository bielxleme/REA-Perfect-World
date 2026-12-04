const value = (id) => Number(document.getElementById(id).value);
const number = (amount, digits = 1) => Number(amount).toLocaleString('pt-BR', {
  minimumFractionDigits: digits,
  maximumFractionDigits: digits,
});
const whole = (amount) => Math.round(amount).toLocaleString('pt-BR');
const set = (id, content) => { document.getElementById(id).textContent = content; };

const updateQuality = () => {
  const professional = value('quality-professional');
  const attributes = value('quality-attributes');
  const materials = value('quality-materials');
  const tools = value('quality-tools');
  const score = 0.45 * professional + 0.15 * attributes + 0.25 * materials + 0.15 * tools;
  set('quality-score', `${number(score)} / 100`);
};

const updateProfit = () => {
  const quantity = Math.max(0, value('profit-quantity'));
  const materials = Math.max(0, value('profit-materials'));
  const extra = Math.max(0, value('profit-extra'));
  const sale = Math.max(0, value('profit-sale'));
  const tax = Math.max(0, value('profit-tax')) / 100;
  const minutes = Math.max(0.0001, value('profit-minutes'));
  const unitCost = materials + extra;
  const cost = quantity * unitCost;
  const revenue = quantity * sale * (1 - tax);
  const profit = revenue - cost;
  const hourly = quantity > 0 ? 60 * (profit / quantity) / minutes : 0;
  const breakEven = tax < 1 ? unitCost / (1 - tax) : NaN;
  set('profit-cost', whole(cost));
  set('profit-revenue', whole(revenue));
  set('profit-total', whole(profit));
  set('profit-hourly', whole(hourly));
  set('profit-break-even', Number.isFinite(breakEven) ? whole(breakEven) : 'indefinido');
};

const updateMastery = () => {
  const level = Math.max(0, value('mastery-level'));
  const base = Math.max(0, value('mastery-base'));
  const maximum = Math.max(0, value('mastery-maximum')) / 100;
  const scale = Math.max(0.0001, value('mastery-scale'));
  const reduction = maximum * level / (level + scale);
  const time = base * (1 - reduction);
  set('mastery-time', `${number(time)} min`);
  set('mastery-reduction', `${number(reduction * 100)}%`);
};

const updateAll = () => {
  updateQuality();
  updateProfit();
  updateMastery();
};

document.querySelectorAll('input').forEach((input) => input.addEventListener('input', updateAll));
updateAll();
