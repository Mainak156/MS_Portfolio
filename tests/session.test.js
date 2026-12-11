const test = require('node:test');
const assert = require('node:assert/strict');
const {
  clearBrowserStorage,
  resetSessionState
} = require('../static/session.js');

test('clears both browser storage scopes', () => {
  const calls = [];
  const local = { clear() { calls.push('local'); } };
  const session = { clear() { calls.push('session'); } };

  clearBrowserStorage(local, session);

  assert.deepEqual(calls, ['local', 'session']);
});

test('resetting a new check-in clears storage and all prior UI state', () => {
  const resets = [];
  resetSessionState({
    clearStorage() { resets.push('storage'); },
    resetShortlist() { resets.push('shortlist'); },
    resetChat() { resets.push('chat'); },
    resetSearch() { resets.push('search'); },
    resetForm() { resets.push('form'); }
  });

  assert.deepEqual(resets, [
    'storage',
    'shortlist',
    'chat',
    'search',
    'form'
  ]);
});
