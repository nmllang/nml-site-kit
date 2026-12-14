(() => {
  for (const node of document.querySelectorAll('.arithmatex')) {
    if (node.querySelector('.katex')) continue;
    const raw = node.textContent.trim();
    const displayMode = raw.startsWith('\\[') && raw.endsWith('\\]');
    try {
      if (!displayMode && !(raw.startsWith('\\(') && raw.endsWith('\\)'))) {
        throw new Error('Unknown math delimiters');
      }
      window.katex.render(raw.slice(2, -2), node, {displayMode, throwOnError: true});
    } catch (error) {
      node.classList.add('katex-error');
      console.error(location.pathname, raw, error);
    }
  }
})();
