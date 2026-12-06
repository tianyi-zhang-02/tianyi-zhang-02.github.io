/* While the sky card is on screen the page is "at-hero": the bar keeps its Email button folded away,
   since the card's own Email me sits right below. Nothing here runs per frame. */
(function () {
  'use strict';
  var root = document.documentElement;

  /* ---- the bar: transparent over the sky, the page's colours below it ------------------------ */
  var hero = document.querySelector('.sky-hero');
  if (hero && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { root.classList.toggle('at-hero', e[0].isIntersecting); },
      { rootMargin: '-60px 0px 0px 0px' }).observe(hero);
  }
})();
