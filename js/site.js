/* MMAK Coaching - nav, reveals, video, before/after slider, video facades, scroll rows. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- nav: transparent at top, blurred bar after scroll, hide on scroll down ---------- */
  var nav = document.querySelector('.nav');
  var menu = document.getElementById('menu');
  var burger = document.querySelector('.burger');
  var sentinel = document.getElementById('sentinel');

  if (nav && sentinel && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (es) {
      nav.classList.toggle('solid', !es[0].isIntersecting);
    }, { rootMargin: '-1px 0px 0px 0px' }).observe(sentinel);
  }

  if (burger && menu) {
    burger.addEventListener('click', function () {
      var open = burger.getAttribute('aria-expanded') === 'true';
      burger.setAttribute('aria-expanded', String(!open));
      menu.classList.toggle('open', !open);
      document.documentElement.style.overflow = !open ? 'hidden' : '';
    });
    menu.addEventListener('click', function (e) {
      if (e.target.closest('a') && menu.classList.contains('open')) burger.click();
    });
  }

  if (nav) {
    var last = window.scrollY;
    var ticking = false;
    var onScroll = function () {
      var y = window.scrollY;
      var open = burger && burger.getAttribute('aria-expanded') === 'true';
      if (Math.abs(y - last) > 6 && !open) {
        nav.classList.toggle('hide', y > last && y > 140);
        last = y;
      } else if (y <= 140) {
        nav.classList.remove('hide');
      }
      ticking = false;
    };
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
    }, { passive: true });
  }

  /* ---------- reveal on scroll ---------- */
  var rv = document.querySelectorAll('[data-rv]');
  if (reduce || !('IntersectionObserver' in window)) {
    rv.forEach(function (el) { el.classList.add('in'); });
  } else {
    var io = new IntersectionObserver(function (es, o) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('in');
        o.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    rv.forEach(function (el) { io.observe(el); });
  }

  /* ---------- looping videos: only play while in view ---------- */
  var vids = document.querySelectorAll('video[data-loop]');
  if (vids.length && 'IntersectionObserver' in window) {
    var vio = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (e.isIntersecting) { var p = e.target.play(); if (p && p.catch) p.catch(function () {}); }
        else e.target.pause();
      });
    }, { threshold: 0.25 });
    vids.forEach(function (v) { vio.observe(v); });
  }

  /* ---------- before / after slider ---------- */
  document.querySelectorAll('[data-ba]').forEach(function (ba) {
    var range = ba.querySelector('.ba-range');
    if (!range) return;
    var set = function () { ba.style.setProperty('--p', range.value + '%'); };
    range.addEventListener('input', set);
    set();
  });

  /* ---------- youtube facades: load the embed on click ---------- */
  document.querySelectorAll('[data-yt]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var id = btn.getAttribute('data-yt');
      var box = btn.querySelector('.yt-th');
      if (!box || box.querySelector('iframe')) return;
      var w = document.createElement('div');
      w.className = 'yt-live';
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1';
      f.title = btn.getAttribute('data-title') || 'Video';
      f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
      f.allowFullscreen = true;
      w.appendChild(f);
      box.appendChild(w);
    });
  });

  /* ---------- calculator: rekent live mee, formule staat in js/calc.js ---------- */
  var calc = document.getElementById('calc-form');
  if (calc && window.MMAKcalc) {
    var uit = {};
    calc.querySelectorAll('[data-out]').forEach(function (el) { uit[el.getAttribute('data-out')] = el; });
    var nl = function (n) { return n.toLocaleString('nl-NL'); };
    var toon = function () {
      var d = new FormData(calc);
      var r = window.MMAKcalc.bereken({
        geslacht: d.get('geslacht'), leeftijd: d.get('leeftijd'), lengte: d.get('lengte'),
        gewicht: d.get('gewicht'), activiteit: d.get('activiteit'), doel: d.get('doel')
      });
      if (!r) {
        ['kcal', 'eiwit', 'bmr', 'onderhoud', 'doel'].forEach(function (k) {
          if (uit[k]) uit[k].textContent = '...';
        });
        if (uit.melding) uit.melding.textContent = 'Vul je leeftijd, lengte en gewicht in.';
        return;
      }
      uit.kcal.textContent = nl(r.kcal);
      uit.eiwit.textContent = nl(r.eiwitMin) + ' tot ' + nl(r.eiwitMax);
      uit.bmr.textContent = nl(r.bmr) + ' kcal';
      uit.onderhoud.textContent = nl(r.onderhoud) + ' kcal';
      uit.doel.textContent = r.doelLabel;
      if (uit.melding) uit.melding.textContent = 'Richtlijn, geen medisch advies.';
    };
    calc.addEventListener('input', toon);
    calc.addEventListener('change', toon);
    calc.addEventListener('submit', function (e) { e.preventDefault(); toon(); });
    toon();
  }

  /* ---------- horizontal scroll rows ---------- */
  document.querySelectorAll('[data-row]').forEach(function (wrapEl) {
    var row = wrapEl.querySelector('.row');
    var prev = wrapEl.querySelector('[data-prev]');
    var next = wrapEl.querySelector('[data-next]');
    if (!row || !prev || !next) return;
    var step = function () {
      var first = row.firstElementChild;
      return first ? first.getBoundingClientRect().width + 18 : row.clientWidth * 0.8;
    };
    var sync = function () {
      prev.disabled = row.scrollLeft < 8;
      next.disabled = row.scrollLeft + row.clientWidth >= row.scrollWidth - 8;
    };
    prev.addEventListener('click', function () { row.scrollBy({ left: -step(), behavior: reduce ? 'auto' : 'smooth' }); });
    next.addEventListener('click', function () { row.scrollBy({ left: step(), behavior: reduce ? 'auto' : 'smooth' }); });
    row.addEventListener('scroll', function () { requestAnimationFrame(sync); }, { passive: true });
    window.addEventListener('resize', sync);
    sync();
  });
})();
