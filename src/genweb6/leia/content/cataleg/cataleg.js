/* Catàleg LEIA: filtre instantani per text i per tipus, i paginació
   dels resultats filtrats, sense recarregar la pàgina. */
(function () {
  'use strict';

  function normalize(text) {
    return (text || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[̀-ͯ]/g, '')
      .replace(/·/g, '');
  }

  function init(section) {
    var input = section.querySelector('.leia-search__input');
    var tags = Array.prototype.slice.call(section.querySelectorAll('.leia-tag'));
    // Filtres de gestió: només hi són per a Product Owner i Webmaster LEIA
    var mine = section.querySelector('.leia-filter-mine');
    var estat = section.querySelector('.leia-filter-estat');
    var cards = Array.prototype.slice.call(section.querySelectorAll('.leia-card'));
    var count = section.querySelector('.leia-cataleg__count');
    var empty = section.querySelector('.leia-cataleg__empty[hidden]');
    var nav = section.querySelector('.leia-pagination');
    var prevItem = nav && nav.querySelector('.leia-pagination__prev');
    var nextItem = nav && nav.querySelector('.leia-pagination__next');
    var msgAll = section.getAttribute('data-msg-all') || '';
    var msgFiltered = section.getAttribute('data-msg-filtered') || '';
    var msgPage = section.getAttribute('data-msg-page') || '{page}';
    var pageSize = parseInt(section.getAttribute('data-page-size'), 10) || 10;
    var total = cards.length;
    var matches = cards;
    var page = 1;
    var countTimer = null;
    var reduceMotion = window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    cards.forEach(function (card) {
      card._leiaSearch = normalize(card.getAttribute('data-search'));
    });

    function pages() {
      return Math.max(1, Math.ceil(matches.length / pageSize));
    }

    function renderNav() {
      if (!nav) { return; }
      var numPages = pages();
      nav.hidden = numPages <= 1;
      Array.prototype.forEach.call(nav.querySelectorAll('.leia-pagination__num'), function (li) {
        li.parentNode.removeChild(li);
      });
      if (numPages <= 1) { return; }

      for (var i = 1; i <= numPages; i += 1) {
        var li = document.createElement('li');
        li.className = 'page-item leia-pagination__num' + (i === page ? ' active' : '');
        var button = document.createElement('button');
        button.type = 'button';
        button.className = 'page-link';
        button.setAttribute('data-page', String(i));
        button.setAttribute('aria-label', msgPage.replace('{page}', i));
        if (i === page) { button.setAttribute('aria-current', 'page'); }
        button.textContent = String(i);
        li.appendChild(button);
        nav.querySelector('.pagination').insertBefore(li, nextItem);
      }
      prevItem.classList.toggle('disabled', page === 1);
      prevItem.querySelector('button').disabled = page === 1;
      nextItem.classList.toggle('disabled', page === numPages);
      nextItem.querySelector('button').disabled = page === numPages;
    }

    function showPage() {
      var start = (page - 1) * pageSize;
      var end = start + pageSize;
      cards.forEach(function (card) { card.hidden = true; });
      matches.slice(start, end).forEach(function (card) { card.hidden = false; });
      renderNav();
    }

    function filter() {
      var words = normalize(input ? input.value : '').split(/\s+/).filter(Boolean);
      var active = tags
        .filter(function (tag) { return tag.getAttribute('aria-pressed') === 'true'; })
        .map(function (tag) { return tag.getAttribute('data-tipus'); });

      var onlyMine = mine && mine.checked;
      var state = estat ? estat.value : '';

      matches = cards.filter(function (card) {
        var matchTipus = !active.length || active.indexOf(card.getAttribute('data-tipus')) !== -1;
        var matchMine = !onlyMine || card.getAttribute('data-mine') === 'true';
        var matchState = !state || card.getAttribute('data-estat-publicacio') === state;
        return matchTipus && matchMine && matchState && words.every(function (word) {
          return card._leiaSearch.indexOf(word) !== -1;
        });
      });

      if (count) {
        var text = matches.length === total
          ? msgAll.replace('{total}', total)
          : msgFiltered.replace('{count}', matches.length).replace('{total}', total);
        // El comptador és una regió aria-live: s'actualitza quan l'usuari
        // para d'escriure, perquè el lector de pantalla no l'anunciï a cada tecla.
        window.clearTimeout(countTimer);
        countTimer = window.setTimeout(function () {
          if (count.textContent !== text) { count.textContent = text; }
        }, 400);
      }
      if (empty) {
        empty.hidden = matches.length !== 0;
      }
      page = 1;
      showPage();
    }

    if (input) {
      input.addEventListener('input', filter);
    }
    if (mine) {
      mine.addEventListener('change', filter);
    }
    if (estat) {
      estat.addEventListener('change', filter);
    }
    tags.forEach(function (tag) {
      tag.addEventListener('click', function () {
        var pressed = tag.getAttribute('aria-pressed') === 'true';
        tag.setAttribute('aria-pressed', pressed ? 'false' : 'true');
        filter();
      });
    });

    if (nav) {
      nav.addEventListener('click', function (event) {
        var button = event.target.closest('button[data-page]');
        if (!button || button.disabled) { return; }
        var target = button.getAttribute('data-page');
        if (target === 'prev') { page -= 1; }
        else if (target === 'next') { page += 1; }
        else { page = parseInt(target, 10); }
        page = Math.min(Math.max(page, 1), pages());
        showPage();
        // Torna a l'inici del llistat i hi porta el focus (lectors de pantalla)
        var title = section.querySelector('.leia-cataleg__title');
        if (title) {
          title.setAttribute('tabindex', '-1');
          title.focus({ preventScroll: true });
          title.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
        }
      });
    }

    // Estat inicial: aplica la paginació i, si el navegador ha restaurat
    // el valor del cercador en tornar enrere, també el filtre.
    filter();
  }

  function boot() {
    Array.prototype.forEach.call(document.querySelectorAll('.leia-cataleg'), init);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
