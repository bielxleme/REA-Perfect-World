const decisions = [
  ['DEC-001', 'Associação entre espécies e classes', 'APPROVED', 'PARTIAL'],
  ['DEC-002', 'Funcionamento das afinidades naturais', 'APPROVED', 'PARTIAL'],
  ['DEC-003', 'Definição das espécies iniciais', 'APPROVED', 'PARTIAL'],
  ['DEC-004', 'Definição das classes iniciais', 'APPROVED', 'PARTIAL'],
  ['DEC-005', 'Sistema de atributos fundamentais e secundários', 'APPROVED', 'PARTIAL'],
  ['DEC-006', 'Sistema de progressão infinita', 'APPROVED', 'PARTIAL'],
  ['DEC-007', 'Sistema de combate', 'APPROVED', 'PARTIAL'],
  ['DEC-008', 'Sistema de equipamentos e itemização', 'APPROVED', 'PARTIAL'],
  ['DEC-009', 'Sistema de habilidades e especializações', 'APPROVED', 'PARTIAL'],
  ['DEC-010', 'Sistema de recursos de combate', 'APPROVED', 'PARTIAL'],
  ['DEC-011', 'Sistema de jogadores artificiais', 'APPROVED', 'PARTIAL'],
  ['DEC-012', 'Sistema de mapas e mundo aberto', 'APPROVED', 'PARTIAL'],
  ['DEC-013', 'Sistema de inimigos e chefes', 'APPROVED', 'PARTIAL'],
  ['DEC-014', 'Sistema de missões e eventos', 'APPROVED', 'PARTIAL'],
  ['DEC-015', 'Sistema de economia e comércio', 'APPROVED', 'PARTIAL'],
  ['DEC-016', 'Sistema de profissões e fabricação', 'APPROVED', 'PARTIAL'],
  ['DEC-017', 'Sistema de morte e recuperação', 'APPROVED', 'PARTIAL'],
  ['DEC-018', 'Sistema de grupos e guildas', 'APPROVED', 'PARTIAL'],
  ['DEC-019', 'Sistema de PvE e PvP', 'APPROVED', 'PARTIAL'],
  ['DEC-020', 'Montarias, voo e transporte', 'APPROVED', 'PARTIAL'],
  ['DEC-021', 'Identidade visual e direção artística', 'APPROVED', 'PARTIAL'],
  ['DEC-022', 'Universo, história e identidade narrativa', 'APPROVED', 'PARTIAL'],
  ['DEC-023', 'Interface e experiência do usuário', 'APPROVED', 'PARTIAL'],
  ['DEC-024', 'Arquitetura do REA Game Studio', 'APPROVED', 'PARTIAL'],
  ['DEC-025', 'Arquitetura tecnológica', 'APPROVED', 'PARTIAL'],
  ['DEC-026', 'Engenharia reversa e investigação de referências', 'APPROVED', 'PARTIAL'],
  ['DEC-027', 'Escopo da primeira versão jogável', 'PENDING', 'PENDING'],
  ['DEC-028', 'Desenvolvimento com múltiplas IAs', 'PENDING', 'PENDING'],
  ['DEC-029', 'Execução autônoma', 'PENDING', 'PENDING'],
  ['DEC-030', 'Testes, distribuição e atualizações', 'PENDING', 'PENDING'],
].map(([id, title, state, record]) => ({ id, title, state, record }));

const search = document.querySelector('#search');
const stateFilter = document.querySelector('#state-filter');
const recordFilter = document.querySelector('#record-filter');
const list = document.querySelector('#decision-list');
const results = document.querySelector('#results');

const decisionLink = (id) => `../decisions/${id}.md`;

function render() {
  const query = search.value.trim().toLocaleLowerCase('pt-BR');
  const visible = decisions.filter((decision) => {
    const matchesSearch = !query || `${decision.id} ${decision.title}`.toLocaleLowerCase('pt-BR').includes(query);
    const matchesState = !stateFilter.value || decision.state === stateFilter.value;
    const matchesRecord = !recordFilter.value || decision.record === recordFilter.value;
    return matchesSearch && matchesState && matchesRecord;
  });

  results.textContent = `${visible.length} de ${decisions.length} decisões`;
  list.replaceChildren(...visible.map((decision) => {
    const article = document.createElement('article');
    article.className = 'decision-card';
    article.innerHTML = `
      <div class="card-topline"><span>${decision.id}</span><span class="chip ${decision.record.toLowerCase()}">${decision.record}</span></div>
      <h3>${decision.title}</h3>
      <p>Estado da decisão: <strong>${decision.state}</strong></p>
      ${decision.id <= 'DEC-026' ? `<a href="${decisionLink(decision.id)}">Abrir registro</a>` : '<span class="muted">Aguardando decisão do responsável.</span>'}
    `;
    return article;
  }));
}

for (const control of [search, stateFilter, recordFilter]) control.addEventListener('input', render);
render();
