/* Liquid glass: what the floating layer does (see the liquid glass section in site.css).
   - Light: on a pointer device the rim of a .glass element is lit from the pointer's side.
   - Press: a glass control or a button swells a little, lights up from the point of contact, leans
     toward the pointer if it is dragged, and springs back on release.
   - Lens: in Chromium each [data-refract] element bends what passes behind its edges, through an SVG
     displacement map drawn for its size. Safari and Firefox cannot filter the backdrop through SVG
     (Safari accepts the syntax and draws nothing), so they keep the frosted glass.
   - The bar: the current section sits on a lens that slides from link to link, its leading edge
     first; on phones the bar draws in while you scroll down and comes back when you scroll up.
   Nothing runs per frame while the page is idle. */
(function () {
  'use strict';
  var root = document.documentElement;
  var still = matchMedia('(prefers-reduced-motion: reduce)');
  var solid = matchMedia('(prefers-reduced-transparency: reduce)');

  /* ---- light: the rim follows the pointer --------------------------------------------------- */
  var lit = null, lightFrame = 0, lastMove = null;
  function unlight() { if (lit) { lit.style.setProperty('--lit', '0'); lit = null; } }
  function light() {
    lightFrame = 0;
    var el = lastMove.target instanceof Element ? lastMove.target.closest('.glass') : null;
    if (lit && lit !== el) unlight();
    if (!el) return;
    var r = el.getBoundingClientRect();
    el.style.setProperty('--lx', ((lastMove.clientX - r.left) / r.width * 100).toFixed(1) + '%');
    el.style.setProperty('--ly', ((lastMove.clientY - r.top) / r.height * 100).toFixed(1) + '%');
    el.style.setProperty('--lit', '1');
    lit = el;
  }
  document.addEventListener('pointermove', function (e) {
    if (e.pointerType !== 'mouse') return;
    lastMove = e;
    if (!lightFrame) lightFrame = requestAnimationFrame(light);
  }, { passive: true });
  document.addEventListener('mouseout', function (e) { if (!e.relatedTarget) unlight(); });

  /* ---- press: swell, light from the point of contact, lean, spring back -------------------- */
  var PRESSABLE = 'a.glass, button.glass, .btn, .bar-cta';
  var pressed = null, origin = null;
  function press(el, x, y) {
    var r = el.getBoundingClientRect();
    el.style.setProperty('--px', (x - r.left).toFixed(0) + 'px');
    el.style.setProperty('--py', (y - r.top).toFixed(0) + 'px');
    el.classList.add('is-pressed');
  }
  function release() {
    if (!pressed) return;
    pressed.classList.remove('is-pressed');
    pressed.style.removeProperty('--dx');
    pressed.style.removeProperty('--dy');
    pressed = null;
  }
  document.addEventListener('pointerdown', function (e) {
    if (e.button !== 0 || !(e.target instanceof Element)) return;
    var el = e.target.closest(PRESSABLE);
    if (!el) return;
    release();
    press(el, e.clientX, e.clientY);
    pressed = el;
    origin = { x: e.clientX, y: e.clientY };
  }, { passive: true });
  document.addEventListener('pointermove', function (e) {
    if (!pressed || still.matches) return;
    function lean(d) { return Math.max(-4, Math.min(4, d * 0.12)).toFixed(1) + 'px'; }
    pressed.style.setProperty('--dx', lean(e.clientX - origin.x));
    pressed.style.setProperty('--dy', lean(e.clientY - origin.y));
  }, { passive: true });
  ['pointerup', 'pointercancel', 'dragstart', 'blur'].forEach(function (type) { window.addEventListener(type, release, true); });
  // a key press on a glass button gets the same swell, from its middle
  document.addEventListener('keydown', function (e) {
    if ((e.key !== 'Enter' && e.key !== ' ') || e.repeat || !(e.target instanceof Element) || !e.target.matches('button.glass, button.btn')) return;
    var el = e.target, r = el.getBoundingClientRect();
    press(el, r.left + r.width / 2, r.top + r.height / 2);
    setTimeout(function () { el.classList.remove('is-pressed'); }, 160);
  });

  /* ---- lens: the edges bend what is behind them (Chromium) ---------------------------------- */
  var brands = navigator.userAgentData && navigator.userAgentData.brands;
  var chromium = !!brands && brands.some(function (b) { return b.brand === 'Chromium'; });
  var lensed = document.querySelectorAll('[data-refract]');
  if (chromium && !solid.matches && lensed.length && 'ResizeObserver' in window) {
    var NS = 'http://www.w3.org/2000/svg';
    var defs = document.createElementNS(NS, 'svg');
    defs.setAttribute('class', 'lg-defs');
    defs.setAttribute('aria-hidden', 'true');
    document.body.appendChild(defs);
    var canvas = document.createElement('canvas');
    var pending = new Set(), drawTimer = 0;

    lensed.forEach(function (el, i) {
      var id = 'lg-lens-' + (i + 1);
      var filter = document.createElementNS(NS, 'filter');
      var image = document.createElementNS(NS, 'feImage');
      var shift = document.createElementNS(NS, 'feDisplacementMap');
      filter.setAttribute('id', id);
      filter.setAttribute('filterUnits', 'userSpaceOnUse');
      filter.setAttribute('primitiveUnits', 'userSpaceOnUse');
      filter.setAttribute('color-interpolation-filters', 'sRGB');
      filter.setAttribute('x', '0');
      filter.setAttribute('y', '0');
      image.setAttribute('x', '0');
      image.setAttribute('y', '0');
      image.setAttribute('preserveAspectRatio', 'none');
      image.setAttribute('result', 'map');
      shift.setAttribute('in', 'SourceGraphic');
      shift.setAttribute('in2', 'map');
      shift.setAttribute('xChannelSelector', 'R');
      shift.setAttribute('yChannelSelector', 'G');
      shift.setAttribute('scale', el.getAttribute('data-refract') || '28');
      filter.appendChild(image);
      filter.appendChild(shift);
      defs.appendChild(filter);
      el._lens = { filter: filter, image: image, w: 0, h: 0 };
      el.style.setProperty('--lg-lens', 'url(#' + id + ')');
    });
    root.classList.add('lg-refract');

    // The map: inside a band along the rounded edge each pixel is pushed toward the middle, most at the
    // rim and easing to nothing at the band's inner side, as a thick convex edge bends light.
    var draw = function (el) {
      var lens = el._lens, w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight);
      if (!w || !h || (w === lens.w && h === lens.h)) return;
      lens.w = w; lens.h = h;
      var radius = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2);
      var band = Math.min(18, h / 2, w / 2);
      canvas.width = w; canvas.height = h;
      var ctx = canvas.getContext('2d'), img = ctx.createImageData(w, h), d = img.data;
      var hx = w / 2 - radius, hy = h / 2 - radius;
      for (var y = 0; y < h; y++) {
        for (var x = 0; x < w; x++) {
          var px = x + 0.5 - w / 2, py = y + 0.5 - h / 2;
          var qx = Math.abs(px) - hx, qy = Math.abs(py) - hy;
          var depth, nx, ny;                                   // distance in from the edge, outward normal
          if (qx > 0 && qy > 0) {
            var len = Math.hypot(qx, qy) || 1;
            depth = radius - len; nx = qx / len; ny = qy / len;
          } else if (qx > qy) {
            depth = radius - qx; nx = 1; ny = 0;
          } else {
            depth = radius - qy; nx = 0; ny = 1;
          }
          if (px < 0) nx = -nx;
          if (py < 0) ny = -ny;
          var k = 4 * (y * w + x), t = depth < band ? 1 - Math.max(0, depth) / band : 0, m = t * t;
          d[k] = 128 - nx * m * 127;
          d[k + 1] = 128 - ny * m * 127;
          d[k + 2] = 128;
          d[k + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
      ['width', 'height'].forEach(function (a, j) {
        var v = String(j ? h : w);
        lens.filter.setAttribute(a, v);
        lens.image.setAttribute(a, v);
      });
      lens.image.setAttribute('href', canvas.toDataURL());
    };
    // while a shape is still moving (the bar drawing in) the old map is stretched to fit; it is redrawn
    // once the shape has settled
    var resized = new ResizeObserver(function (entries) {
      entries.forEach(function (entry) { pending.add(entry.target); });
      clearTimeout(drawTimer);
      drawTimer = setTimeout(function () { pending.forEach(draw); pending.clear(); }, 140);
    });
    lensed.forEach(function (el) { draw(el); resized.observe(el); });
  }

  /* ---- lenses: the bar's current section, the blog's topic switch ---------------------------- */
  // Whatever is current (a link with aria-current, a button with aria-pressed="true") sits on a lens
  // that slides to the next one, its leading edge first.
  function lens(box, current) {
    var mark = document.createElement('span');
    mark.className = 'nav-lens';
    mark.setAttribute('aria-hidden', 'true');
    box.insertBefore(mark, box.firstChild);
    var at = null;
    var place = function (animate) {
      var item = box.querySelector(current);
      if (!item || !item.offsetWidth) { mark.classList.remove('is-on'); at = null; return; }
      var to = { left: item.offsetLeft, width: item.offsetWidth };
      if (at && at.left === to.left && at.width === to.width) return;   // already there, or on its way
      var moving = mark.getAnimations();
      if (moving.length && at) {               // still sliding: carry on from where it is now
        var now = getComputedStyle(mark);
        at = { left: parseFloat(now.left), width: parseFloat(now.width) };
      }
      moving.forEach(function (a) { a.cancel(); });
      if (at && animate && !still.matches && (at.left !== to.left)) {
        // the lens stretches over both, then lets go of the old one
        var span = to.left > at.left
          ? { left: at.left, width: to.left + to.width - at.left }
          : { left: to.left, width: at.left + at.width - to.left };
        mark.animate([
          { left: at.left + 'px', width: at.width + 'px' },
          { left: span.left + 'px', width: span.width + 'px', offset: 0.42 },
          { left: to.left + 'px', width: to.width + 'px' }
        ], { duration: 560, easing: 'cubic-bezier(.3, .8, .3, 1)' });
      }
      mark.style.left = to.left + 'px';
      mark.style.width = to.width + 'px';
      mark.classList.add('is-on');
      at = to;
    };
    new MutationObserver(function () { place(true); }).observe(box, { subtree: true, attributes: true, attributeFilter: ['aria-current', 'aria-pressed'] });
    // shown, hidden or resized: put it in place without a slide
    if ('ResizeObserver' in window) new ResizeObserver(function () { place(false); }).observe(box);
    else window.addEventListener('resize', function () { place(false); });
    place(false);
  }
  var nav = document.querySelector('.portfolio-bar :is(.section-nav, .bar-links)');
  if (nav) lens(nav, 'a[aria-current]');
  document.querySelectorAll('.topic-switch, .read-seg').forEach(function (box) { lens(box, 'button[aria-pressed="true"]'); });

  /* ---- page to page: a post's title flies between its row and its page ---------------------- */
  // The post page names its title in the stylesheet; here the row that was followed takes the same
  // name for the length of the transition. A post being left notes its address for the next page
  // (the site sends no referrer).
  var post = document.querySelector('.post[data-post]');
  function row(slug) {                        // the visible one: a featured post is both a card and a row
    if (!slug || post) return null;
    return Array.prototype.find.call(document.querySelectorAll('[data-post="' + slug + '"] .post-name'),
      function (el) { return el.offsetParent !== null; }) || null;
  }
  function name(title, transition) {
    if (!title || !transition) return;
    title.style.viewTransitionName = 'post-title';
    transition.finished.finally(function () { title.style.viewTransitionName = ''; });
  }
  window.addEventListener('pageswap', function (e) {
    if (!e.viewTransition) return;
    if (post) { try { sessionStorage.setItem('left-post', post.getAttribute('data-post')); } catch (error) {} return; }
    var to = e.activation && e.activation.entry && /\/blog\/([^/]+)\/?$/.exec(new URL(e.activation.entry.url).pathname);
    if (to) name(row(to[1]), e.viewTransition);
  });
  // coming back, the row takes the name in theme-init.js, which runs before the first paint

  /* ---- a post: its title docks into the bar ------------------------------------------------- */
  // Once the large title has scrolled up under the bar, the bar shows it in small type, and beneath it
  // the section being read. Nothing runs while the page is still.
  var docked = document.querySelector('.bar-title');
  var big = document.querySelector('.post-title');
  if (docked && big && 'IntersectionObserver' in window) {
    var section = docked.querySelector('.bar-section');
    var heads = Array.prototype.slice.call(document.querySelectorAll('.post-body h2'));
    new IntersectionObserver(function (entries) {
      var e = entries[0];
      root.classList.toggle('title-docked', !e.isIntersecting && e.boundingClientRect.top < 64);
    }, { rootMargin: '-64px 0px 0px 0px' }).observe(big);
    var reading = null, sectionFrame = 0;
    var follow = function () {
      sectionFrame = 0;
      var now = '';
      for (var i = 0; i < heads.length && heads[i].getBoundingClientRect().top < 140; i++) now = heads[i].textContent;
      if (now === reading) return;
      var first = reading === null;
      reading = now;
      section.textContent = now;
      if (!first && now && !still.matches) {
        section.animate([{ opacity: 0, transform: 'translateY(5px)' }, { opacity: 1, transform: 'none' }], { duration: 280, easing: 'cubic-bezier(.2, .7, .2, 1)' });
      }
    };
    window.addEventListener('scroll', function () { if (!sectionFrame) sectionFrame = requestAnimationFrame(follow); }, { passive: true });
    follow();
  }

  /* ---- the bar: on phones it draws in while you scroll down -------------------------------- */
  var phone = matchMedia('(max-width: 760px)');
  var toggle = document.querySelector('.sections-toggle');
  var lastY = window.scrollY, tuckFrame = 0;
  function tuck() {
    tuckFrame = 0;
    var y = window.scrollY, dy = y - lastY;
    var open = toggle && toggle.getAttribute('aria-expanded') === 'true';
    if (!phone.matches || still.matches || open || y < 120) { root.classList.remove('bar-tucked'); lastY = y; return; }
    if (Math.abs(dy) < 8) return;
    root.classList.toggle('bar-tucked', dy > 0);
    lastY = y;
  }
  window.addEventListener('scroll', function () { if (!tuckFrame) tuckFrame = requestAnimationFrame(tuck); }, { passive: true });
  if (toggle) toggle.addEventListener('click', tuck);
})();
