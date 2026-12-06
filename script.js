// Footer year (all pages)
var yr = document.getElementById('yr');
if (yr) yr.textContent = new Date().getFullYear();

// Theme toggle. The site is light unless the dark theme is pinned; clicking pins an
// explicit choice. The pre-paint script in <head> applies the stored value.
(function () {
  var buttons = document.querySelectorAll('.theme-toggle');
  if (!buttons.length) return;

  function current() {
    var pinned = document.documentElement.getAttribute('data-theme');
    return pinned === 'dark' ? 'dark' : 'light';   // the site is light unless dark is pinned
  }

  function label() {
    var text = 'Switch to ' + (current() === 'dark' ? 'light' : 'dark') + ' theme';
    buttons.forEach(function (b) {
      b.setAttribute('aria-label', text);
      b.setAttribute('title', text);
    });
  }

  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      var next = current() === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
      label();
    });
  });

  label();
})();

// Draw-on animation for the Fig. 1 ROC curves (home only); skipped for reduced-motion users.
if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  document.querySelectorAll('.draw').forEach(function (p, i) {
    var L = p.getTotalLength();
    p.style.strokeDasharray = L;
    p.style.strokeDashoffset = L;
    p.getBoundingClientRect(); // force layout
    p.style.transition = 'stroke-dashoffset 1.1s ' + (0.25 + i * 0.35) + 's cubic-bezier(.4,0,.2,1)';
    p.style.strokeDashoffset = '0';
  });
}

// One-page sidebar: expandable sub-navigation, mobile menu, and scroll spy.
(function () {
  var nav = document.getElementById('side-nav');
  if (!nav) return;

  var groups = Array.prototype.slice.call(nav.querySelectorAll('.side-group'));
  var toggle = document.querySelector('.nav-toggle');
  var links = Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));

  links.forEach(function (link) {
    link.addEventListener('click', function (event) {
      var id = link.getAttribute('href').slice(1);
      var target = document.getElementById(id);
      if (target) {
        event.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        history.replaceState(null, '', '#' + id);
      }
      document.body.classList.remove('nav-open');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    });
  });

  if (toggle) {
    toggle.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  var sections = Array.prototype.slice.call(document.querySelectorAll('.onepage-section[data-section]'));
  if (!('IntersectionObserver' in window)) return;

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      var id = entry.target.getAttribute('data-section');
      var active = nav.querySelector('[data-nav-section="' + id + '"]');
      groups.forEach(function (group) { group.classList.toggle('active', group === active); });
    });
  }, { rootMargin: '-18% 0px -68% 0px', threshold: 0 });

  sections.forEach(function (section) { observer.observe(section); });
})();

(function () {
  var photo = document.querySelector('.photo-stage img');
  var video = document.getElementById('mountain-film');
  var toggle = document.querySelector('[data-film-toggle]');
  if (!photo || !video || !toggle || !video.canPlayType('video/mp4')) return;
  var label = toggle.querySelector('span');
  function showPhoto() {
    video.pause();
    video.hidden = true;
    photo.hidden = false;
    label.textContent = 'Play time-lapse';
  }
  function toggleFilm(event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (!video.hidden) return showPhoto();
    if (!video.hasAttribute('src')) video.src = toggle.href;
    video.hidden = false;
    photo.hidden = true;
    label.textContent = 'Back to photo';
    video.play().catch(function () { /* Native controls remain available if autoplay is blocked. */ });
  }
  toggle.addEventListener('click', toggleFilm);
  video.addEventListener('error', function () {
    showPhoto();
    label.textContent = 'Open video file';
    toggle.removeEventListener('click', toggleFilm);
  });
  document.querySelector('[data-panorama-open]').addEventListener('click', showPhoto);
  window.addEventListener('pagehide', showPhoto);
})();

(function () {
  var dialog = document.querySelector('.panorama-dialog');
  var openButtons = document.querySelectorAll('[data-panorama-open]');
  if (!dialog || !openButtons.length || typeof dialog.showModal !== 'function') return;

  var viewport = dialog.querySelector('.panorama-viewport');
  var image = dialog.querySelector('.panorama-image');
  var level = dialog.querySelector('[data-panorama-level]');
  var status = dialog.querySelector('[data-panorama-status]');
  var scale = 1;
  var offsetX = 0;
  var offsetY = 0;
  var fullLoaded = false;
  var pointers = new Map();
  var dragStart = null;
  var pinchStart = null;

  function say(text) {
    status.textContent = text;
  }

  function baseSize() {
    return { width: image.offsetWidth, height: image.offsetHeight };
  }

  function clampOffsets() {
    var base = baseSize();
    var maxX = Math.max(0, (base.width * scale - viewport.clientWidth) / 2);
    var maxY = Math.max(0, (base.height * scale - viewport.clientHeight) / 2);
    offsetX = Math.max(-maxX, Math.min(maxX, offsetX));
    offsetY = Math.max(-maxY, Math.min(maxY, offsetY));
  }

  function renderPanorama() {
    clampOffsets();
    image.style.transform = 'translate(-50%,-50%) translate3d(' + offsetX + 'px,' + offsetY + 'px,0) scale(' + scale + ')';
    level.textContent = Math.round(scale * 100) + '%';
  }

  function loadFull() {
    if (fullLoaded) return;
    fullLoaded = true;
    say('Loading 18,493px original…');
    var full = image.getAttribute('data-full-src');
    var loader = new Image();
    loader.onload = function () {
      image.src = full;
      say('Full-resolution original');
      renderPanorama();
    };
    loader.onerror = function () {
      fullLoaded = false;
      say('Preview mode · original unavailable');
    };
    loader.src = full;
  }

  function setZoom(next, clientX, clientY) {
    var previous = scale;
    scale = Math.max(1, Math.min(20, next));
    if (clientX != null && clientY != null) {
      var rect = viewport.getBoundingClientRect();
      var pointX = clientX - rect.left - rect.width / 2;
      var pointY = clientY - rect.top - rect.height / 2;
      offsetX = pointX - (pointX - offsetX) * (scale / previous);
      offsetY = pointY - (pointY - offsetY) * (scale / previous);
    }
    if (scale >= 2.5) loadFull();
    else if (scale > 1) {
      if (image.naturalWidth > 3000) say('Zoomed view · full-resolution original');
      else say('Zoomed view · 3000px preview');
    }
    renderPanorama();
  }

  function fitPanorama() {
    scale = 1;
    offsetX = 0;
    offsetY = 0;
    if (image.naturalWidth > 3000) say('Fit view · full-resolution original');
    else say('Fit view · 3000px preview');
    renderPanorama();
  }

  openButtons.forEach(function (openButton) {
    openButton.addEventListener('click', function (event) {
      event.preventDefault();
      dialog.showModal();
      document.body.classList.add('panorama-open');
      requestAnimationFrame(fitPanorama);
    });
  });

  dialog.querySelector('[data-panorama-close]').addEventListener('click', function () { dialog.close(); });
  dialog.querySelector('[data-panorama-fit]').addEventListener('click', fitPanorama);
  dialog.querySelector('[data-panorama-in]').addEventListener('click', function () { setZoom(scale * 1.35); });
  dialog.querySelector('[data-panorama-out]').addEventListener('click', function () { setZoom(scale / 1.35); });
  dialog.querySelector('[data-panorama-actual]').addEventListener('click', function () {
    loadFull();
    setZoom(Math.min(20, 18493 / Math.max(1, baseSize().width)));
  });

  dialog.addEventListener('close', function () {
    document.body.classList.remove('panorama-open');
    fitPanorama();
  });

  dialog.addEventListener('click', function (event) {
    if (event.target === dialog) dialog.close();
  });

  viewport.addEventListener('wheel', function (event) {
    event.preventDefault();
    setZoom(scale * Math.exp(-event.deltaY * .0015), event.clientX, event.clientY);
  }, { passive: false });

  viewport.addEventListener('dblclick', function (event) {
    setZoom(scale > 1.1 ? 1 : 2.5, event.clientX, event.clientY);
  });

  viewport.addEventListener('pointerdown', function (event) {
    viewport.setPointerCapture(event.pointerId);
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    viewport.classList.add('is-dragging');
    if (pointers.size === 1) dragStart = { x: event.clientX, y: event.clientY, offsetX: offsetX, offsetY: offsetY };
    if (pointers.size === 2) {
      var points = Array.from(pointers.values());
      pinchStart = { distance: Math.hypot(points[1].x - points[0].x, points[1].y - points[0].y), scale: scale };
    }
  });

  viewport.addEventListener('pointermove', function (event) {
    if (!pointers.has(event.pointerId)) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (pointers.size === 2 && pinchStart) {
      var points = Array.from(pointers.values());
      var distance = Math.hypot(points[1].x - points[0].x, points[1].y - points[0].y);
      setZoom(pinchStart.scale * distance / Math.max(1, pinchStart.distance));
    } else if (dragStart && scale > 1) {
      offsetX = dragStart.offsetX + event.clientX - dragStart.x;
      offsetY = dragStart.offsetY + event.clientY - dragStart.y;
      renderPanorama();
    }
  });

  function releasePointer(event) {
    pointers.delete(event.pointerId);
    if (!pointers.size) {
      dragStart = null;
      pinchStart = null;
      viewport.classList.remove('is-dragging');
    } else if (pointers.size === 1) {
      var point = Array.from(pointers.values())[0];
      dragStart = { x: point.x, y: point.y, offsetX: offsetX, offsetY: offsetY };
      pinchStart = null;
    }
  }

  viewport.addEventListener('pointerup', releasePointer);
  viewport.addEventListener('pointercancel', releasePointer);
  window.addEventListener('resize', renderPanorama);
})();

// Refresh public GitHub star counts without credentials. The checked-in values
// remain visible when the API is unavailable or its anonymous rate limit is hit.
(function () {
  var projects = document.querySelectorAll('[data-github-repo]');
  if (!projects.length || !window.fetch) return;

  function formatStars(count) {
    return count >= 1000 ? (count / 1000).toFixed(1) + 'k' : count.toLocaleString('en-US');
  }

  function render(project, count) {
    var value = project.querySelector('[data-github-star-count]');
    var badge = project.querySelector('.oss-stars');
    if (!value || !badge || !Number.isFinite(count)) return;
    value.textContent = formatStars(count);
    badge.setAttribute('aria-label', count.toLocaleString('en-US') + ' GitHub stars');
  }

  // one request per repository, however many places on the page show its stars
  var byRepo = {};
  projects.forEach(function (project) {
    var repo = project.getAttribute('data-github-repo');
    if (repo) (byRepo[repo] = byRepo[repo] || []).push(project);
  });

  Object.keys(byRepo).forEach(function (repo) {
    var shown = byRepo[repo];
    function renderAll(count) { shown.forEach(function (project) { render(project, count); }); }

    var cacheKey = 'github-stars:' + repo;
    try {
      var cached = JSON.parse(localStorage.getItem(cacheKey));
      if (cached && Number.isFinite(cached.count)) {
        renderAll(cached.count);
      }
    } catch (error) {}

    var path = repo.split('/').map(encodeURIComponent).join('/');
    fetch('https://api.github.com/repos/' + path, {
      headers: { Accept: 'application/vnd.github+json' },
      referrerPolicy: 'no-referrer'
    })
      .then(function (response) {
        if (!response.ok) throw new Error('GitHub API request failed');
        return response.json();
      })
      .then(function (data) {
        var count = data.stargazers_count;
        if (!Number.isFinite(count)) return;
        renderAll(count);
        try { localStorage.setItem(cacheKey, JSON.stringify({ count: count, savedAt: Date.now() })); } catch (error) {}
      })
      .catch(function () {});
  });
})();

// Load the third-party Spotify player only after an explicit visitor action.
(function () {
  var mount = document.querySelector('[data-spotify-embed]');
  if (!mount) return;
  var button = mount.querySelector('[data-spotify-load]');
  if (!button) return;

  button.addEventListener('click', function () {
    var source = mount.getAttribute('data-src');
    if (!source) return;

    var frame = document.createElement('iframe');
    frame.className = 'spotify-embed';
    frame.src = source;
    frame.width = '100%';
    frame.height = '352';
    frame.loading = 'lazy';
    frame.title = "Tianyi's Spotify playlist";
    frame.referrerPolicy = 'no-referrer';
    frame.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
    frame.allowFullscreen = true;
    mount.replaceWith(frame);
  });
})();
