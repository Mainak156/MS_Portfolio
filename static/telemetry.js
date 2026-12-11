(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  root.PortfolioTelemetry = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const endpoint = '/api/events';
  let queue = [];
  let timer = null;

  function schedule() {
    if (timer !== null) return;
    timer = setTimeout(() => flush(false), 5000);
  }

  function flush(useBeacon) {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
    if (!queue.length) return;

    const events = queue;
    queue = [];
    const body = JSON.stringify({ events });
    const canBeacon =
      useBeacon &&
      typeof navigator !== 'undefined' &&
      typeof navigator.sendBeacon === 'function';

    if (canBeacon) {
      const blob = new Blob([body], { type: 'application/json' });
      if (navigator.sendBeacon(endpoint, blob)) return;
    }

    fetch(endpoint, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body,
      keepalive: true
    }).catch(() => {
      queue = [...events, ...queue];
    });
  }

  function trackEvent(eventType, detail = {}) {
    queue.push({
      event_type: String(eventType),
      event_detail: detail
    });
    schedule();
  }

  function setupLifecycleFlush() {
    if (typeof document === 'undefined') return;
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') flush(true);
    });
    window.addEventListener('pagehide', () => flush(true));
  }

  setupLifecycleFlush();

  return {
    trackEvent,
    flush
  };
});
