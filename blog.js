/* /blog/: narrow the list to one topic. ?topic= in the address picks one on arrival; the topics on
   each post link here that way. Without this script every post shows. */
(() => {
  const box = document.querySelector('.topics');
  if (!box) return;
  const buttons = Array.from(box.querySelectorAll('button'));
  const rows = Array.from(document.querySelectorAll('.row[data-topics]'));

  function show(topic) {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.topic === topic)));
    rows.forEach(row => { row.hidden = Boolean(topic) && !row.dataset.topics.split(' ').includes(topic); });
  }
  // the rows that stay move to their new places, the others fade
  function glide(change) {
    if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return change();
    const name = on => rows.forEach((row, i) => { row.style.viewTransitionName = on ? 'row-' + i : ''; row.style.viewTransitionClass = on ? 'row' : ''; });
    name(true);
    const moving = document.startViewTransition(change);
    moving.ready.catch(() => {});   // a second choice came before this one could move
    moving.finished.finally(() => name(false));
  }
  buttons.forEach(b => b.addEventListener('click', () => {
    const url = new URL(location.href);
    if (b.dataset.topic) url.searchParams.set('topic', b.dataset.topic); else url.searchParams.delete('topic');
    history.replaceState(null, '', url);
    glide(() => show(b.dataset.topic));
  }));

  const asked = new URLSearchParams(location.search).get('topic') || '';
  box.hidden = false;
  show(buttons.some(b => b.dataset.topic === asked) ? asked : '');
})();
