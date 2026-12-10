const test = require('node:test');
const assert = require('node:assert/strict');
const {
  matchesItem,
  setupSearchControls
} = require('../static/search.js');

function fakeElement() {
  const listeners = {};
  return {
    value: '',
    hidden: false,
    focused: false,
    addEventListener(type, listener) {
      listeners[type] = listener;
    },
    dispatch(type, event = {}) {
      listeners[type]?.({ preventDefault() {}, ...event });
    },
    focus() {
      this.focused = true;
    }
  };
}

test('filters project items case-insensitively across searchable fields', () => {
  const item = {
    title: 'Evidence Framework',
    subtitle: 'Personal project',
    summary: 'A citation-first framework.',
    category: 'project',
    domain_tags: ['RAG & LLM Reliability'],
    tech_stack: ['Python', 'ChromaDB'],
    highlights: ['Architectural retrieval and verification'],
    topics: [],
    primary_language: 'Python',
    proof_label: ''
  };

  assert.equal(matchesItem(item, 'rag'), true);
  assert.equal(matchesItem(item, 'ARCHITECTURAL'), true);
  assert.equal(matchesItem(item, 'missing'), false);
});

test('Enter submits and clear actions restore an empty query', () => {
  const input = fakeElement();
  const clearButton = fakeElement();
  const emptyClearButton = fakeElement();
  const queries = [];
  const submissions = [];

  setupSearchControls({
    input,
    clearButton,
    emptyClearButton,
    onQueryChange(query) {
      queries.push(query);
    },
    onSubmit(query) {
      submissions.push(query);
    }
  });

  input.value = 'RAG';
  input.dispatch('input');
  input.dispatch('keydown', { key: 'Enter' });
  assert.deepEqual(submissions, ['RAG']);

  clearButton.dispatch('click');
  assert.equal(input.value, '');
  assert.equal(input.focused, true);
  assert.deepEqual(queries.at(-1), '');
  assert.equal(clearButton.hidden, true);
});
