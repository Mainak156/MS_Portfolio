const test = require('node:test');
const assert = require('node:assert/strict');
const {
  trackEvent,
  flush
} = require('../static/telemetry.js');

test('batches telemetry events into one non-blocking request', async () => {
  const requests = [];
  global.fetch = async (url, options) => {
    requests.push({ url, options });
    return { ok: true };
  };

  trackEvent('click', { element_label: 'Inspect Specs' });
  trackEvent('search', { query: 'RAG', result_count: 2 });
  flush(false);
  await new Promise(resolve => setImmediate(resolve));

  assert.equal(requests.length, 1);
  assert.equal(requests[0].url, '/api/events');
  assert.equal(requests[0].options.keepalive, true);
  assert.deepEqual(JSON.parse(requests[0].options.body), {
    events: [
      {
        event_type: 'click',
        event_detail: { element_label: 'Inspect Specs' }
      },
      {
        event_type: 'search',
        event_detail: { query: 'RAG', result_count: 2 }
      }
    ]
  });
});
