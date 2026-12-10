(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  root.PortfolioSearch = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  function normalize(value) {
    return String(value ?? '').trim().toLowerCase();
  }

  function values(value) {
    return Array.isArray(value) ? value : [value];
  }

  function itemSearchText(item) {
    return [
      item.title,
      item.subtitle,
      item.summary,
      item.category,
      item.primary_language,
      item.proof_label,
      ...values(item.domain_tags),
      ...values(item.tech_stack),
      ...values(item.highlights),
      ...values(item.topics)
    ].map(normalize).join(' ');
  }

  function matchesItem(item, query) {
    const normalizedQuery = normalize(query);
    return !normalizedQuery || itemSearchText(item).includes(normalizedQuery);
  }

  function setupSearchControls({
    input,
    clearButton,
    emptyClearButton,
    onQueryChange,
    onSubmit
  }) {
    function clearSearch() {
      input.value = '';
      onQueryChange('');
      clearButton.hidden = true;
      input.focus();
    }

    function updateFromInput() {
      const query = input.value;
      onQueryChange(query);
      clearButton.hidden = !query.trim();
    }

    input.addEventListener('input', updateFromInput);
    input.addEventListener('keydown', event => {
      if (event.key !== 'Enter') return;
      event.preventDefault();
      onSubmit(input.value);
    });
    clearButton.addEventListener('click', clearSearch);
    emptyClearButton.addEventListener('click', clearSearch);
    updateFromInput();
  }

  return {
    itemSearchText,
    matchesItem,
    normalize,
    setupSearchControls
  };
});
