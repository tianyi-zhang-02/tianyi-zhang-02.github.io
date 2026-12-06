(() => {
  const navigation = document.querySelector('.portfolio-bar .section-nav');
  if (!navigation) return;

  const toggle = document.querySelector('.sections-toggle');
  const mobile = window.matchMedia('(max-width: 760px)');
  const setOpen = open => {
    toggle.setAttribute('aria-expanded', String(open));
    navigation.classList.toggle('is-open', open);
  };
  toggle.hidden = false;
  toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
  navigation.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || !mobile.matches || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    setOpen(false);
    const target = document.getElementById(link.hash.slice(1));
    if (target) {
      if (!target.hasAttribute('tabindex')) target.tabIndex = -1;
      target.focus({ preventScroll: true });
    }
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
      setOpen(false);
      toggle.focus();
    }
  });
  const dismissOutside = event => {
    if (!navigation.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
  };
  document.addEventListener('pointerdown', dismissOutside);
  document.addEventListener('focusin', dismissOutside);
  mobile.addEventListener('change', () => { setOpen(false); scheduleUpdate(); });
  const destinations = Array.from(navigation.querySelectorAll('a[href^="#"]'))
    .map(link => ({ link, section: document.getElementById(link.hash.slice(1)) }))
    .filter(destination => destination.section);
  let scheduled = false;
  let currentLink = null;

  function updateCurrentSection() {
    scheduled = false;
    let activeLink = null;
    for (const destination of destinations) {
      if (destination.link.classList.contains('mobile-shortcut') && !mobile.matches) continue;
      if (destination.section.getBoundingClientRect().top <= 150) {
        activeLink = destination.link;
      }
    }
    if (activeLink === currentLink) return;
    if (currentLink) currentLink.removeAttribute('aria-current');
    if (activeLink) {
      activeLink.setAttribute('aria-current', 'location');
      if (navigation.scrollWidth > navigation.clientWidth) {
        const bounds = navigation.getBoundingClientRect();
        const linkBounds = activeLink.getBoundingClientRect();
        if (linkBounds.left < bounds.left) {
          navigation.scrollTo({ left: navigation.scrollLeft + linkBounds.left - bounds.left, behavior: 'auto' });
        } else if (linkBounds.right > bounds.right) {
          navigation.scrollTo({ left: navigation.scrollLeft + linkBounds.right - bounds.right, behavior: 'auto' });
        }
      }
    }
    currentLink = activeLink;
  }

  function scheduleUpdate() {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(updateCurrentSection);
  }

  window.addEventListener('scroll', scheduleUpdate, { passive: true });
  window.addEventListener('resize', scheduleUpdate);
  window.addEventListener('pageshow', scheduleUpdate);
  scheduleUpdate();
})();

(() => {
  const root = document.documentElement;
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const sections = document.querySelectorAll('.portfolio-refined .compact-section');
  if (calm || !('IntersectionObserver' in window) || !sections.length) return;
  root.classList.add('tx-reveal');
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('is-in');
      observer.unobserve(entry.target);
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
  sections.forEach(section => {
    if (section.getBoundingClientRect().top < window.innerHeight) section.classList.add('is-in');
    observer.observe(section);
  });
})();

// Copy the email address in the invitation chapter; the button appears only where the clipboard works.
(() => {
  const button = document.querySelector('.copy-email');
  if (!button || !navigator.clipboard || !window.isSecureContext) return;
  const label = button.textContent;
  let timer = 0;
  button.hidden = false;
  button.addEventListener('click', () => {
    navigator.clipboard.writeText(button.dataset.copy).then(() => {
      button.textContent = 'Copied';
      button.classList.add('is-done');
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = label; button.classList.remove('is-done'); }, 1800);
    }).catch(() => {});
  });
})();

// The notes' figures in the Cooking AGI card, one at a time. While the card is on screen they move on by
// themselves: the dot for the figure showing fills as it waits (a CSS animation), and the end of that
// fill shows the next one, so the timing lives in the stylesheet. Hovering, keyboard focus, the pause
// button or leaving the screen holds it. Under reduced motion the dots still pick a figure, nothing moves.
(() => {
  const gallery = document.querySelector('[data-gallery]');
  if (!gallery) return;
  const slides = Array.from(gallery.querySelectorAll('.slide'));
  const dots = Array.from(gallery.querySelectorAll('.dot'));
  const nav = gallery.querySelector('.gallery-nav');
  const pause = gallery.querySelector('.gallery-pause');
  if (slides.length < 2 || dots.length !== slides.length || !nav) return;
  let index = Math.max(0, slides.findIndex(slide => slide.classList.contains('is-active')));
  const show = next => {
    index = (next + slides.length) % slides.length;
    slides.forEach((slide, i) => slide.classList.toggle('is-active', i === index));
    dots.forEach((dot, i) => (i === index ? dot.setAttribute('aria-current', 'true') : dot.removeAttribute('aria-current')));
  };
  nav.hidden = false;
  dots.forEach((dot, i) => dot.addEventListener('click', () => show(i)));
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    if (pause) pause.hidden = true;
    return;
  }
  gallery.addEventListener('animationend', event => {
    if (event.animationName === 'dot-fill') show(index + 1);
  });
  if (pause) {
    pause.addEventListener('click', () => {
      const paused = gallery.classList.toggle('is-paused');
      pause.setAttribute('aria-label', paused ? 'Play the figures' : 'Pause the figures');
    });
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries => {
      gallery.classList.toggle('is-offscreen', !entries[0].isIntersecting);
    }).observe(gallery);
  }
})();
