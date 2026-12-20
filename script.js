// The homepage's photo: the time-lapse plays in its place, and the panorama opens in a viewer.
// Both changes are one movement: what was there grows or shrinks into what comes next.
// `along` lists what sits below and only has to move out of the way.
function morph(from, to, change, along) {
  var names = (along || []).map(function (el, i) { return [el, 'along-' + i]; });
  function put(list, on) { list.forEach(function (pair) { pair[0].style.viewTransitionName = on ? pair[1] : ''; }); }
  if (!document.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { change(); return Promise.resolve(); }
  put(names.concat([[from, 'mountain']]), true);
  var moving = document.startViewTransition(function () {
    from.style.viewTransitionName = '';
    change();
    to.style.viewTransitionName = 'mountain';
  });
  moving.ready.catch(function () { /* a second change came before this one could move */ });
  return moving.finished.finally(function () { put(names.concat([[to, 'mountain']]), false); });
}

(function () {
  var photo = document.querySelector('.photo-stage img');
  var video = document.getElementById('mountain-film');
  var toggle = document.querySelector('[data-film-toggle]');
  if (!photo || !video || !toggle || !video.canPlayType('video/mp4')) return;
  var label = toggle, stage = photo.closest('.photo-stage'), waiting = 0;
  var figure = stage.parentNode, below = [figure.querySelector('figcaption'), document.querySelector('main')];
  function showPhoto() {
    clearTimeout(waiting);
    waiting = 0;
    video.pause();
    video.hidden = true;
    photo.hidden = false;
    label.textContent = 'Play time-lapse';
  }
  function toggleFilm(event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (!video.hidden) { morph(stage, stage, showPhoto, below); return; }
    if (waiting) return;
    // the photo stays until the film has its first picture, or a moment at most
    if (!video.hasAttribute('src')) { video.preload = 'auto'; video.src = toggle.href; }
    label.textContent = 'Loading…';
    waiting = setTimeout(showFilm, 1500);
    if (video.readyState >= 2) showFilm(); else video.addEventListener('loadeddata', showFilm, { once: true });
  }
  function showFilm() {
    if (!waiting) return;
    clearTimeout(waiting);
    waiting = 0;
    morph(stage, stage, function () {
      video.hidden = false;
      photo.hidden = true;
      label.textContent = 'Back to photo';
      video.play().catch(function () { /* Native controls remain available if autoplay is blocked. */ });
    }, below).then(function () {
      if (!video.hidden) figure.scrollIntoView({ block: 'nearest' });   // the film is taller than the photo
    });
  }
  toggle.addEventListener('click', toggleFilm);
  video.addEventListener('error', function () {
    showPhoto();
    label.textContent = 'Open video file';
    toggle.removeEventListener('click', toggleFilm);
  });
  document.querySelectorAll('[data-panorama-open]').forEach(function (opener) { opener.addEventListener('click', showPhoto); });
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
      openViewer();
    });
    // fetch the viewer's picture as soon as someone is about to open it
    ['pointerenter', 'focus', 'pointerdown'].forEach(function (type) {
      openButton.addEventListener(type, function () { image.loading = 'eager'; }, { once: true });
    });
  });

  // the photo on the page grows into the viewer, and on the way back shrinks into its place
  var photo = document.querySelector('.photo-stage img');
  function openViewer() {
    image.loading = 'eager';
    var ready = image.complete && image.naturalWidth ? Promise.resolve()
      : Promise.race([image.decode().catch(function () {}), new Promise(function (done) { setTimeout(done, 600); })]);
    ready.then(function () {
      if (dialog.open) return;
      morph(photo, image, function () {
        dialog.showModal();
        dialog.focus();      // the viewer itself, so no button opens with a focus ring
        document.body.classList.add('panorama-open');
        fitPanorama();
      });
    });
  }
  function closeViewer() {
    if (!dialog.open) return;
    if (scale > 3) { dialog.close(); return; }      // far in, there is no whole photo to shrink
    morph(image, photo, function () { dialog.close(); });
  }
  dialog.addEventListener('cancel', function (event) { event.preventDefault(); closeViewer(); });

  dialog.querySelector('[data-panorama-close]').addEventListener('click', closeViewer);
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
    if (event.target === dialog) closeViewer();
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
