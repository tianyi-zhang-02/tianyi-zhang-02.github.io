/* A post's reading choices (read.js), applied before the first paint so the text does not jump. */
(function () {
  var root = document.documentElement;
  try {
    var font = localStorage.getItem('read-font'), size = localStorage.getItem('read-size');
    if (font === 'sans') root.setAttribute('data-read-font', font);
    if (size === 'small' || size === 'large') root.setAttribute('data-read-size', size);
  } catch (error) {}
})();
