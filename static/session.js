(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  root.PortfolioSession = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  function clearBrowserStorage(localStorageRef, sessionStorageRef) {
    localStorageRef.clear();
    sessionStorageRef.clear();
  }

  function resetSessionState({
    clearStorage,
    resetShortlist,
    resetChat,
    resetSearch,
    resetForm
  }) {
    clearStorage();
    resetShortlist();
    resetChat();
    resetSearch();
    resetForm();
  }

  return {
    clearBrowserStorage,
    resetSessionState
  };
});
