/* /blog/: the topic switch. Picking a topic narrows the list to its posts; the rows that stay glide
   to their new places and the others fade (a same-page view transition), and the selected topic sits
   on the switch's lens (glass.js). ?topic= in the address picks one on arrival, so a topic can be
   linked; the topic pills on each post link here that way. Without this script every post shows. */
(() => {
  const box = document.querySelector('.topic-switch');
  if (!box) return;
  const buttons = Array.from(box.querySelectorAll('button[data-topic]'));
  const list = document.querySelector('.blog-list');
  const card = list && list.querySelector('.post-feature');
  const rows = Array.from(document.querySelectorAll('.blog-list .post-row'));
  const none = document.querySelector('.post-none');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');
  const known = new Set(buttons.map(b => b.dataset.topic));

  // each row and the card get a name of their own, so the transition can move them
  rows.forEach((row, i) => { row.style.viewTransitionName = 'post-row-' + i; });
  if (card) card.style.viewTransitionName = 'post-feature';

  function show(topic) {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.topic === topic)));
    // all posts: the featured one is the card (the stylesheet hides its row); one topic: the card
    // steps aside and its row stands in
    list.classList.toggle('is-narrowed', Boolean(topic));
    if (card) card.hidden = Boolean(topic);
    let shown = 0;
    rows.forEach(row => {
      const on = !topic || row.dataset.topics.split(' ').includes(topic);
      row.hidden = !on;
      if (on) shown++;
    });
    if (none) none.hidden = shown > 0 || !topic;
  }

  function pick(topic) {
    const url = new URL(location.href);
    if (topic) url.searchParams.set('topic', topic); else url.searchParams.delete('topic');
    history.replaceState(null, '', url);
    if (!document.startViewTransition || still.matches) return show(topic);
    document.documentElement.classList.add('is-filtering');
    document.startViewTransition(() => show(topic)).finished.finally(() => {
      document.documentElement.classList.remove('is-filtering');
    });
  }

  buttons.forEach(b => b.addEventListener('click', () => {
    if (b.getAttribute('aria-pressed') !== 'true') pick(b.dataset.topic);
  }));
  // arrow keys move along the switch, as in a segmented control
  box.addEventListener('keydown', event => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    const at = buttons.indexOf(document.activeElement);
    if (at < 0) return;
    event.preventDefault();
    buttons[(at + step + buttons.length) % buttons.length].focus();
  });

  const asked = new URLSearchParams(location.search).get('topic') || '';
  box.hidden = false;
  show(known.has(asked) ? asked : '');
})();
