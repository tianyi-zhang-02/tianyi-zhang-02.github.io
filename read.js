/* A post's reading aids.
   - Aa beside the date opens a small panel: the text in Serif (New York on Apple devices, the default)
     or Sans, and a smaller or larger size. The choice is kept for every post; theme-init.js applies it before the first
     paint, so the text does not jump.
   - A term with a dotted underline explains itself: hover or focus it, or tap it on a touch screen, and
     a card shows its definition and our Cooking AGI note on it. The same definitions are listed
     at the end of the post, so without this script nothing is lost. */
(() => {
  const root = document.documentElement;
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');

  /* ---- reading settings ------------------------------------------------------------------- */
  const toggle = document.querySelector('.read-toggle');
  const panel = document.getElementById('read-pop');
  if (toggle && panel) {
    toggle.hidden = false;
    const place = () => {
      const r = toggle.getBoundingClientRect();
      panel.style.top = Math.round(r.bottom + window.scrollY + 8) + 'px';
      panel.style.right = Math.max(12, Math.round(root.clientWidth - r.right)) + 'px';
    };
    const open = show => {
      toggle.setAttribute('aria-expanded', String(show));
      if (show) {
        place();
        panel.hidden = false;
        requestAnimationFrame(() => panel.classList.add('is-open'));
      } else {
        panel.classList.remove('is-open');
        setTimeout(() => { if (!panel.classList.contains('is-open')) panel.hidden = true; }, still.matches ? 0 : 220);
      }
    };
    toggle.addEventListener('click', () => open(toggle.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('pointerdown', event => {
      if (!panel.hidden && !panel.contains(event.target) && !toggle.contains(event.target)) open(false);
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !panel.hidden) { open(false); toggle.focus(); }
    });
    window.addEventListener('resize', () => { if (!panel.hidden) place(); });

    const settings = [['font', 'read-font'], ['size', 'read-size']];
    const sync = () => settings.forEach(([key, attr]) => {
      const now = root.getAttribute('data-' + attr) || '';
      panel.querySelectorAll('[data-' + key + ']').forEach(b => b.setAttribute('aria-pressed', String(b.dataset[key] === now)));
    });
    settings.forEach(([key, attr]) => {
      panel.querySelectorAll('[data-' + key + ']').forEach(button => button.addEventListener('click', () => {
        const value = button.dataset[key];
        if (value) root.setAttribute('data-' + attr, value); else root.removeAttribute('data-' + attr);
        try { if (value) localStorage.setItem(attr, value); else localStorage.removeItem(attr); } catch (error) {}
        sync();
      }));
    });
    sync();
  }

  /* ---- terms ------------------------------------------------------------------------------ */
  const terms = Array.from(document.querySelectorAll('.post-body .term[data-term]'));
  if (!terms.length) return;
  const card = document.createElement('div');
  card.className = 'term-pop';
  card.id = 'term-pop';
  card.setAttribute('role', 'tooltip');
  card.hidden = true;
  document.body.appendChild(card);

  let current = null, hideTimer = 0, showTimer = 0, touched = false, wasOpen = false;

  function fill(term) {
    const entry = document.getElementById('term-' + term.dataset.term);
    card.replaceChildren();
    if (!entry) return false;
    const title = document.createElement('strong');
    title.textContent = entry.querySelector('dt').textContent;
    card.append(title, ...Array.from(entry.querySelector('dd').childNodes, node => node.cloneNode(true)));
    return true;
  }
  function place(term) {
    const r = term.getBoundingClientRect(), w = card.offsetWidth, h = card.offsetHeight;
    const below = r.bottom + 10 + h < window.innerHeight - 12 || r.top - 10 - h < 12;
    const left = Math.min(window.innerWidth - w - 12, Math.max(12, r.left + r.width / 2 - w / 2));
    card.style.left = Math.round(left) + 'px';
    card.style.top = Math.round(below ? r.bottom + 10 : r.top - 10 - h) + 'px';
    card.style.transformOrigin = `${Math.round(r.left + r.width / 2 - left)}px ${below ? '0' : '100%'}`;
  }
  function show(term) {
    clearTimeout(hideTimer);
    if (current === term) return;
    if (current) current.removeAttribute('aria-describedby');
    if (!fill(term)) return;
    current = term;
    term.setAttribute('aria-describedby', 'term-pop');
    card.hidden = false;
    card.classList.remove('is-open');
    place(term);
    requestAnimationFrame(() => card.classList.add('is-open'));
  }
  function hide(soon) {
    clearTimeout(showTimer);
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      if (!current) return;
      current.removeAttribute('aria-describedby');
      current = null;
      card.classList.remove('is-open');
      setTimeout(() => { if (!current) card.hidden = true; }, still.matches ? 0 : 200);
    }, soon ? 160 : 0);
  }

  terms.forEach(term => {
    term.addEventListener('pointerenter', event => {
      if (event.pointerType !== 'mouse') return;
      clearTimeout(showTimer);
      showTimer = setTimeout(() => show(term), 90);
    });
    term.addEventListener('pointerleave', event => { if (event.pointerType === 'mouse') hide(true); });
    term.addEventListener('focus', () => show(term));
    term.addEventListener('blur', event => { if (!card.contains(event.relatedTarget)) hide(true); });
    // on a touch screen the first tap explains the term; a second tap follows its link. Whether it was
    // already open is noted on the way down, since the tap's own focus opens it before the click
    term.addEventListener('pointerdown', event => { touched = event.pointerType !== 'mouse'; wasOpen = current === term; });
    term.addEventListener('click', event => {
      if (touched && !wasOpen) { event.preventDefault(); show(term); }
    });
  });
  card.addEventListener('pointerenter', () => clearTimeout(hideTimer));
  card.addEventListener('pointerleave', event => { if (event.pointerType === 'mouse') hide(true); });
  card.addEventListener('focusout', event => { if (!card.contains(event.relatedTarget) && event.relatedTarget !== current) hide(true); });
  document.addEventListener('pointerdown', event => {
    if (current && !card.contains(event.target) && !event.target.closest('.term')) hide(false);
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && current) { const t = current; hide(false); t.focus(); } });
  let frame = 0;
  window.addEventListener('scroll', () => {
    if (!current || frame) return;
    frame = requestAnimationFrame(() => { frame = 0; if (current) place(current); });
  }, { passive: true });
})();
