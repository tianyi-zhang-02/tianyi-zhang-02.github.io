/* After hours: one song, drawn as a field of characters like the sky at the top of the page.
   The field breathes on its own; the pointer lifts the wave where it passes, a click sends a ripple
   out both ways, and once the player is open the whole field plays a little louder. Nothing here
   listens to the music itself: Spotify's player is a separate frame. Spotify loads only after the
   visitor presses play. With reduced motion the field is drawn once and stays still. */
(function () {
  'use strict';
  var section = document.querySelector('.after-hours');
  if (!section) return;

  var screen = section.querySelector('.after-hours-screen');
  var invitation = section.querySelector('.after-hours-invitation');
  var canvas = section.querySelector('.ah-field');
  var slot = section.querySelector('.ah-player');
  var playButton = section.querySelector('.after-hours-play');
  var closeButton = section.querySelector('.after-hours-close');
  var status = section.querySelector('.after-hours-status');
  var SRC = 'https://open.spotify.com/embed/track/59c2xv2kMzYM6HR9oY6BIa?utm_source=generator&theme=0';
  var player = null;

  /* ---- the player ------------------------------------------------------------------------- */
  playButton.hidden = false;
  playButton.addEventListener('click', function () {
    if (player) return;
    player = document.createElement('iframe');
    player.title = 'Sweet Boy by Malcolm Todd, Spotify player';
    player.src = SRC;
    player.height = '152';
    player.loading = 'lazy';
    player.referrerPolicy = 'no-referrer';
    player.allow = 'autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture';
    player.addEventListener('load', function () { status.textContent = ''; });
    player.addEventListener('error', function () { status.textContent = 'The player could not load. You can still listen on Spotify.'; });
    slot.appendChild(player);
    section.classList.add('is-playing');
    closeButton.hidden = false;
    status.textContent = 'Loading Spotify…';
    setPlaying(true);
    closeButton.focus({ preventScroll: true });
  });
  closeButton.addEventListener('click', function () {
    if (!player) return;
    player.remove();
    player = null;
    section.classList.remove('is-playing');
    closeButton.hidden = true;
    status.textContent = '';
    setPlaying(false);
    playButton.focus({ preventScroll: true });
  });

  /* ---- the field -------------------------------------------------------------------------- */
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext('2d');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var RAMP = '.:-=+*#%@';                       // thin at the wave's edge, dense at its core
  var CW = 9, CH = 15;                           // one character cell, in CSS pixels
  var W = 0, H = 0, cols = 0, rows = 0, room = 0;   // room: the rows above the words, where the wave lives
  var colours = {};
  var pointer = -1e3, pointerGoal = -1e3;        // the column under the pointer, eased
  var energy = 0.55, energyGoal = 0.55, playing = false;
  var ripples = [];
  var start = performance.now(), last = 0, raf = 0, inView = false, visible = false;

  function readColours() {
    var cs = getComputedStyle(screen);
    colours.dim = cs.getPropertyValue('--dim').trim() || '#7b766d';
    colours.muted = cs.getPropertyValue('--muted').trim() || '#aaa498';
    colours.ink = cs.getPropertyValue('--ink').trim() || '#f1ede5';
    colours.signal = cs.getPropertyValue('--signal').trim() || '#df5a35';
  }

  function resize() {
    var box = screen.getBoundingClientRect();
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    W = box.width; H = box.height;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = '500 12px ui-monospace, "SF Mono", Menlo, Consolas, monospace';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    cols = Math.floor(W / CW); rows = Math.floor(H / CH);
    measure();
  }
  function measure() { room = Math.max(4, (invitation.offsetTop - 12) / CH); }

  function setPlaying(on) {
    playing = on;
    energyGoal = on ? 1 : 0.55;
    resize();                                   // the card grows to hold the player, so the wave keeps its room
    draw((performance.now() - start) / 1000);
  }

  // how far the wave rises at one column: a slow swell, a quicker shimmer, tapered at the ends,
  // plus whatever the pointer and the ripples add (returned separately so it can be coloured)
  function lift(c, t) {
    var extra = 0;
    if (pointer > -100) extra += 0.38 * Math.exp(-Math.pow((c - pointer) / 6, 2));
    for (var i = 0; i < ripples.length; i++) {
      var r = ripples[i], age = t - r.t, reach = age * 46, fade = 0.55 * Math.exp(-age * 1.3);
      extra += fade * (Math.exp(-Math.pow((c - r.c - reach) / 3, 2)) + Math.exp(-Math.pow((c - r.c + reach) / 3, 2)));
    }
    return extra;
  }
  function height(c, t) {
    var x = c / Math.max(1, cols - 1);
    var taper = 0.3 + 0.7 * Math.pow(Math.sin(Math.PI * x), 0.7);
    var swell = 0.5 + 0.5 * Math.sin(c * 0.19 + t * 1.6) * Math.sin(c * 0.043 - t * 0.55);
    var shimmer = 0.5 + 0.5 * Math.sin(c * 1.31 + t * 4.7) * Math.sin(c * 0.71 - t * 3.1);
    var beat = playing ? 1 + 0.2 * Math.pow(Math.max(0, Math.sin(t * Math.PI * 2 / 0.86)), 6) : 1;
    return taper * (0.28 + 0.62 * swell + 0.22 * shimmer) * energy * beat;
  }

  function draw(t) {
    ctx.clearRect(0, 0, W, H);
    var mid = room * 0.5, span = room * 0.46;   // the wave keeps to the space above the words, whatever their height
    for (var c = 0; c < cols; c++) {
      var extra = lift(c, t);
      var half = Math.min(1.25, height(c, t) + extra) * span;
      var lo = Math.max(0, Math.floor(mid - half)), hi = Math.min(rows - 1, Math.ceil(mid + half));
      var lit = extra > 0.12;
      var x = c * CW + CW / 2;
      for (var r = lo; r <= hi; r++) {
        var d = Math.abs(r - mid) / Math.max(half, 0.5);           // 0 at the wave's spine, 1 at its edge
        if (d > 1) continue;
        var k = Math.min(RAMP.length - 1, Math.floor((1 - d) * RAMP.length));
        ctx.fillStyle = lit ? colours.signal : (d < 0.35 ? (playing ? colours.signal : colours.muted) : colours.dim);
        ctx.fillText(RAMP[k], x, r * CH + CH / 2);
      }
      // a faint baseline where the wave is quiet
      if (half < 0.6) { ctx.fillStyle = colours.dim; ctx.fillText('·', x, mid * CH + CH / 2); }
    }
  }

  function frame(now) {
    raf = 0;
    if (!visible) return;
    if (now - last >= 33) {                     // about thirty frames a second is plenty for this
      last = now;
      var t = (now - start) / 1000;
      energy += (energyGoal - energy) * 0.06;
      pointer += (pointerGoal - pointer) * 0.25;
      ripples = ripples.filter(function (r) { return t - r.t < 3; });
      draw(t);
    }
    raf = requestAnimationFrame(frame);
  }
  function play() { if (!raf && !reduce && visible) raf = requestAnimationFrame(frame); }

  readColours(); resize(); draw(0);

  new MutationObserver(function () { readColours(); if (reduce) draw(0); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  window.addEventListener('resize', function () { resize(); draw((performance.now() - start) / 1000); });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { inView = e[0].isIntersecting; visible = inView && !document.hidden; play(); }).observe(screen);
  } else { inView = true; visible = !document.hidden; play(); }
  document.addEventListener('visibilitychange', function () { visible = inView && !document.hidden; play(); });

  if (reduce) return;
  screen.addEventListener('pointermove', function (e) {
    pointerGoal = (e.clientX - screen.getBoundingClientRect().left) / CW;
    if (pointer < -100) pointer = pointerGoal;
  });
  screen.addEventListener('pointerleave', function () { pointerGoal = -1e3; pointer = -1e3; });
  canvas.addEventListener('pointerdown', function (e) {
    var c = (e.clientX - screen.getBoundingClientRect().left) / CW;
    ripples.push({ c: c, t: (performance.now() - start) / 1000 });
  });
  playButton.addEventListener('pointerenter', function () { if (!playing) energyGoal = 0.8; });
  playButton.addEventListener('pointerleave', function () { if (!playing) energyGoal = 0.55; });
})();
