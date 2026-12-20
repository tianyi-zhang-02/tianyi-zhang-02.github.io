/* Loaded in the head of every page, so it runs before the first paint.
   - A post's reading choices (read.js) are applied here, so the text does not jump.
   - Opening a post from a list, its title flies from the row to the top of the post, and the lines
     below step in after it; going back, the title returns to its row. Browsers without cross-document
     view transitions, and reduced motion (see site.css), simply change page. */
(function () {
  var root = document.documentElement;
  var isPost = /^\/blog\/[\w-]+\/$/.test(location.pathname);
  function remember(value) { try { sessionStorage.setItem('title-flight', value); } catch (error) {} }
  function recall() {
    try { var v = sessionStorage.getItem('title-flight'); sessionStorage.removeItem('title-flight'); return v; } catch (error) { return null; }
  }
  function inView(el) { var r = el.getBoundingClientRect(); return r.bottom > 0 && r.top < window.innerHeight; }

  if (isPost) {
    try {
      var font = localStorage.getItem('read-font'), size = localStorage.getItem('read-size');
      if (font === 'sans') root.setAttribute('data-read-font', font);
      if (size === 'small' || size === 'large') root.setAttribute('data-read-size', size);
    } catch (error) {}
  }

  var flying = null;
  function name(title) {
    if (flying) flying.style.viewTransitionName = '';
    flying = title;
    if (title) title.style.viewTransitionName = 'post-title';
  }
  document.addEventListener('click', function (e) {
    var link = e.target.closest && e.target.closest('.row.bare :is(h2, h3) a');
    if (!link || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    name(link.parentNode);
    remember('to-post');
  });
  // a post being left: its title only flies if it is still on screen
  window.addEventListener('pageswap', function () {
    var title = isPost && document.querySelector('.post-title');
    if (!title) return;
    if (inView(title)) remember(location.pathname); else title.style.viewTransitionName = 'none';
  });
  window.addEventListener('pagereveal', function (e) {
    var flight = recall();
    if (isPost) {
      var big = document.querySelector('.post-title');
      if (big) big.style.viewTransitionName = '';
      if (e.viewTransition && flight === 'to-post') {
        root.classList.add('arriving');
        setTimeout(function () { root.classList.remove('arriving'); }, 1200);
      }
      return;
    }
    var link = e.viewTransition && Array.prototype.find.call(document.querySelectorAll('.row.bare :is(h2, h3) a'),
      function (a) { return a.pathname === flight; });
    name(link && inView(link) ? link.parentNode : null);
    if (flying) e.viewTransition.finished.finally(function () { name(null); });
  });
})();
