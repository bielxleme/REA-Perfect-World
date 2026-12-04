const baseline = Object.freeze({ species: 3, classes: 6, combinations: 18 });

const species = document.querySelector('#species');
const classes = document.querySelector('#classes');
const combinations = document.querySelector('#combinations');
const growth = document.querySelector('#growth');
const restore = document.querySelector('#restore');

function readPositiveInteger(input) {
  const value = Number.parseInt(input.value, 10);
  return Number.isSafeInteger(value) && value > 0 ? value : 1;
}

function render() {
  const total = readPositiveInteger(species) * readPositiveInteger(classes);
  const delta = ((total / baseline.combinations) - 1) * 100;
  combinations.textContent = total.toLocaleString('pt-BR');
  growth.textContent = `${delta >= 0 ? '+' : ''}${delta.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`;
}

for (const input of [species, classes]) input.addEventListener('input', render);
restore.addEventListener('click', () => {
  species.value = String(baseline.species);
  classes.value = String(baseline.classes);
  render();
});

render();
