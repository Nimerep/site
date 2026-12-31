(() => {
  const directory = document.querySelector('#certifications');
  if (!directory) return;

  const controls = directory.querySelector('.credential-controls');
  const filter = directory.querySelector('.credential-filters');
  const buttons = [...filter.querySelectorAll('button')];
  const search = directory.querySelector('#credential-search');
  const cards = [...directory.querySelectorAll('.credential-card')];
  const count = directory.querySelector('.credential-count');
  const empty = directory.querySelector('.credential-empty');
  let selected = 'all';
  const normalize = value => value.toLocaleLowerCase('hr').normalize('NFD').replace(/\p{M}/gu, '');
  const searchTerms = cards.map(card => normalize(card.textContent));

  function applyFilters() {
    const terms = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    let visible = 0;
    cards.forEach((card, index) => {
      const matchesTopic = selected === 'all' || card.dataset.topic === selected;
      card.hidden = !matchesTopic || !terms.every(term => searchTerms[index].includes(term));
      if (!card.hidden) visible++;
    });
    count.textContent = 'Prikazano ' + visible + ' od ' + cards.length;
    empty.hidden = visible !== 0;
  }

  buttons.forEach(button => button.addEventListener('click', () => {
    selected = button.dataset.filter;
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    applyFilters();
  }));
  search.addEventListener('input', applyFilters);
  controls.hidden = false;
  applyFilters();
})();
