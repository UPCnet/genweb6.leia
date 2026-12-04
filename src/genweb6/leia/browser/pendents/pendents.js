/* Pendents d'aprovació LEIA: cercador de la taula i camp de motiu, que
   només es mostra (i és obligatori) en retornar el recurs a esborrany. */
(function () {
  'use strict';

  var REJECT = 'reject';

  function normalize(text) {
    return (text || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[̀-ͯ]/g, '')
      .replace(/·/g, '');
  }

  function initSearch(section) {
    var input = section.querySelector('#leia-pendents-search');
    var rows = Array.prototype.slice.call(section.querySelectorAll('tbody tr'));
    var empty = section.querySelector('.leia-pendents__empty[hidden]');
    if (!input) { return; }
    rows.forEach(function (row) {
      row._leiaSearch = normalize(row.getAttribute('data-search'));
    });

    function filter() {
      var words = normalize(input.value).split(/\s+/).filter(Boolean);
      var visible = 0;
      rows.forEach(function (row) {
        var match = words.every(function (word) {
          return row._leiaSearch.indexOf(word) !== -1;
        });
        row.hidden = !match;
        if (match) { visible += 1; }
      });
      if (empty) { empty.hidden = visible !== 0; }
    }

    input.addEventListener('input', filter);
    filter();
  }

  function initForm(form) {
    var select = form.querySelector('.leia-pendents__transition');
    var wrapper = form.querySelector('.leia-pendents__comment');
    var comment = wrapper && wrapper.querySelector('input');
    if (!select || !comment) { return; }

    function update() {
      var reject = select.value === REJECT;
      wrapper.hidden = !reject;
      comment.required = reject;
    }

    select.addEventListener('change', function () {
      update();
      if (select.value === REJECT) { comment.focus(); }
    });
    update();
  }

  function boot() {
    Array.prototype.forEach.call(document.querySelectorAll('.leia-pendents'), initSearch);
    Array.prototype.forEach.call(document.querySelectorAll('.leia-pendents__form'), initForm);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
