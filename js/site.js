/* MMAK Coaching - nav, reveals, video, before/after slider, video facades, scroll rows. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- hero arrow: slow, soft glide into the site (native smooth scroll is too quick) ---------- */
  var dip = document.querySelector('a.dip');
  if (dip) dip.addEventListener('click', function (e) {
    var to = document.querySelector(dip.getAttribute('href'));
    if (!to || reduce) return;
    e.preventDefault();
    var from = window.scrollY;
    var dist = to.getBoundingClientRect().top - (parseFloat(getComputedStyle(to).scrollMarginTop) || 0);
    var dur = 1600, t0 = null;
    var ease = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
    var stop = function () { t0 = -1; };
    window.addEventListener('wheel', stop, { once: true, passive: true });
    window.addEventListener('touchstart', stop, { once: true, passive: true });
    requestAnimationFrame(function step(now) {
      if (t0 === -1) return;
      if (t0 === null) t0 = now;
      var p = Math.min((now - t0) / dur, 1);
      window.scrollTo(0, from + dist * ease(p));
      if (p < 1) requestAnimationFrame(step);
    });
  });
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

  /* ---------- before / after slider: pointer drag anywhere, knob glides after the finger (lerp) ---------- */
  document.querySelectorAll('[data-ba]').forEach(function (ba) {
    var range = ba.querySelector('.ba-range');
    if (!range) return;
    var cur = 50, target = 50, raf = 0, drag = false;
    var paint = function () { ba.style.setProperty('--p', cur.toFixed(2) + '%'); range.value = cur; };
    var loop = function () {
      cur += (target - cur) * (reduce ? 1 : .22);
      if (Math.abs(target - cur) < .05) cur = target;
      paint();
      raf = cur === target ? 0 : requestAnimationFrame(loop);
    };
    var aim = function (v) { target = Math.max(0, Math.min(100, v)); if (!raf) raf = requestAnimationFrame(loop); };
    var at = function (e) { var r = ba.getBoundingClientRect(); return (e.clientX - r.left) / r.width * 100; };
    ba.addEventListener('pointerdown', function (e) {
      if (e.button) return;
      drag = true; ba.setPointerCapture(e.pointerId); ba.classList.add('is-drag'); aim(at(e));
    });
    ba.addEventListener('pointermove', function (e) { if (drag) aim(at(e)); });
    var end = function () { drag = false; ba.classList.remove('is-drag'); };
    ba.addEventListener('pointerup', end);
    ba.addEventListener('pointercancel', end);
    range.addEventListener('input', function () { aim(+range.value); }); // keyboard
    paint();
  });

  /* ---------- cookietoestemming ---------- */
  var CKEY = 'mmak_consent';
  var CJAAR = 365 * 864e5; // na 12 maanden opnieuw vragen
  var banner = document.getElementById('cc');
  var dlg = document.getElementById('cc-dlg');
  var keuze = (function () {
    try {
      var o = JSON.parse(localStorage.getItem(CKEY) || 'null');
      if (o && o.v === 1 && typeof o.ts === 'number' && Date.now() - o.ts < CJAAR) return o;
    } catch (e) {}
    return null;
  })();

  function consentOp(cat) {
    if (cat === 'noodzakelijk') return true;
    return !!(keuze && keuze[cat]);
  }
  window.mmakConsent = consentOp;

  function toonBanner(aan) {
    if (!banner) return;
    if (aan) {
      banner.hidden = false;
      requestAnimationFrame(function () { banner.classList.add('in'); });
    } else {
      banner.classList.remove('in');
      banner.hidden = true;
    }
  }

  function bewaarKeuze(media, marketing) {
    keuze = { v: 1, media: !!media, marketing: !!marketing, ts: Date.now() };
    try { localStorage.setItem(CKEY, JSON.stringify(keuze)); } catch (e) {}
    toonBanner(false);
    sluitDlg();
    document.dispatchEvent(new CustomEvent('mmak:consent', {
      bubbles: true, detail: { media: keuze.media, marketing: keuze.marketing }
    }));
  }

  /* houdt de tab-focus binnen een geopend venster */
  function vangFocus(box, e) {
    if (e.key !== 'Tab') return;
    var f = box.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])');
    if (!f.length) return;
    var eerste = f[0];
    var laatste = f[f.length - 1];
    if (e.shiftKey && document.activeElement === eerste) { e.preventDefault(); laatste.focus(); }
    else if (!e.shiftKey && document.activeElement === laatste) { e.preventDefault(); eerste.focus(); }
  }

  var ccTerug = null;
  function openDlg() {
    if (!dlg) return;
    dlg.querySelectorAll('[data-cat]').forEach(function (i) {
      if (!i.disabled) i.checked = consentOp(i.getAttribute('data-cat'));
    });
    ccTerug = document.activeElement;
    dlg.hidden = false;
    var eerste = dlg.querySelector('.cc-x');
    if (eerste) eerste.focus();
  }
  function sluitDlg() {
    if (!dlg || dlg.hidden) return;
    dlg.hidden = true;
    if (ccTerug && ccTerug.focus && document.contains(ccTerug)) ccTerug.focus();
    ccTerug = null;
  }
  if (dlg) dlg.addEventListener('keydown', function (e) { vangFocus(dlg.querySelector('.cc-box'), e); });

  document.addEventListener('click', function (e) {
    var knop = e.target.closest && e.target.closest('[data-cc]');
    if (!knop) return;
    var wat = knop.getAttribute('data-cc');
    if (wat === 'all') bewaarKeuze(true, true);
    else if (wat === 'need') bewaarKeuze(false, false);
    else if (wat === 'open') openDlg();
    else if (wat === 'close') sluitDlg();
    else if (wat === 'save') {
      var aan = {};
      dlg.querySelectorAll('[data-cat]').forEach(function (i) { aan[i.getAttribute('data-cat')] = i.checked; });
      bewaarKeuze(aan.media, aan.marketing);
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && dlg && !dlg.hidden) { e.stopPropagation(); sluitDlg(); }
  });

  if (!keuze) toonBanner(true);

  /* ---------- youtube facades: embed pas na toestemming voor externe media ---------- */
  function speelVideo(btn, box) {
    var vraag = box.querySelector('.yt-ask');
    if (vraag) box.removeChild(vraag);
    box.classList.remove('vraagt');
    if (box.querySelector('iframe')) return;
    var w = document.createElement('div');
    w.className = 'yt-live';
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + btn.getAttribute('data-yt') + '?autoplay=1';
    f.title = btn.getAttribute('data-title') || 'Video';
    f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
    f.allowFullscreen = true;
    w.appendChild(f);
    box.appendChild(w);
  }

  function vraagMedia(btn, box) {
    if (box.querySelector('.yt-ask')) return;
    var vraag = document.createElement('div');
    vraag.className = 'yt-ask';
    var tekst = document.createElement('p');
    tekst.textContent = 'Deze video komt van YouTube. Accepteer externe media om af te spelen.';
    var ok = document.createElement('button');
    ok.type = 'button';
    ok.className = 'btn btn-red';
    ok.textContent = 'Accepteer en speel af';
    ok.addEventListener('click', function () {
      bewaarKeuze(true, consentOp('marketing'));
      speelVideo(btn, box);
    });
    vraag.appendChild(tekst);
    vraag.appendChild(ok);
    var link = btn.getAttribute('data-link');
    if (link) {
      var a = document.createElement('a');
      a.className = 'arrow';
      a.href = link;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = 'Op YouTube bekijken';
      vraag.appendChild(a);
    }
    box.appendChild(vraag);
    box.classList.add('vraagt');
    ok.focus();
  }

  document.querySelectorAll('[data-yt]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var box = btn.closest('.yt-th');
      if (!box || box.querySelector('iframe')) return;
      if (consentOp('media')) speelVideo(btn, box);
      else vraagMedia(btn, box);
    });
  });

  /* speelt de wachtende video alsnog zodra externe media via de banner wordt geaccepteerd */
  document.addEventListener('mmak:consent', function (e) {
    if (!e.detail || !e.detail.media) return;
    document.querySelectorAll('.yt-ask').forEach(function (vraag) {
      var box = vraag.parentNode;
      var btn = box.querySelector('[data-yt]');
      if (btn) speelVideo(btn, box);
    });
  });

  /* ---------- calculator: rekent live mee, formule staat in js/calc.js ---------- */
  var calc = document.getElementById('calc-form');
  if (calc && window.MMAKcalc) {
    var uit = {};
    document.querySelectorAll('[data-out]').forEach(function (el) { uit[el.getAttribute('data-out')] = el; });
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

  /* ---------- aanmelden voor de mail ---------- */
  function veld(f, naam) {
    var el = f.querySelector('[name="' + naam + '"]');
    return el ? String(el.value || '').trim() : '';
  }

  document.querySelectorAll('form[data-mail]').forEach(function (f) {
    var knop = f.querySelector('button[type=submit]');
    var ok = f.querySelector('.mform-ok');
    var err = f.querySelector('.mform-err');

    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (f.classList.contains('bezig') || f.classList.contains('is-ok')) return;
      if (f.checkValidity && !f.checkValidity()) { f.reportValidity(); return; }
      if (veld(f, '_honey')) { f.classList.add('is-ok'); if (ok) ok.hidden = false; return; }

      var label = knop ? knop.textContent : '';
      f.classList.add('bezig');
      if (knop) { knop.disabled = true; knop.textContent = 'Versturen...'; }
      if (err) err.hidden = true;

      var data = {
        naam: veld(f, 'naam'),
        email: veld(f, 'email'),
        bron: f.getAttribute('data-bron') || '',
        _subject: f.getAttribute('data-subject') || '',
        _template: 'table',
        _captcha: 'false',
        _honey: ''
      };
      if (f.hasAttribute('data-calc')) {
        var lees = function (k) {
          var el = document.querySelector('[data-out="' + k + '"]');
          return el ? el.textContent.trim() : '';
        };
        data.kcal = lees('kcal');
        data.eiwit = lees('eiwit');
        data.doel = lees('doel');
      }

      fetch(f.getAttribute('data-mail'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(data)
      })
        .then(function (r) {
          if (!r.ok) throw new Error('status ' + r.status);
          return r.json();
        })
        .then(function () {
          f.classList.remove('bezig');
          f.classList.add('is-ok');
          if (ok) ok.hidden = false;
        })
        .catch(function () {
          f.classList.remove('bezig');
          if (knop) { knop.disabled = false; knop.textContent = label; }
          if (err) err.hidden = false; // de ingevulde velden blijven staan
        });
    });
  });

  /* ---------- popup: pas na de cookiekeuze, daarna een keer per 30 dagen ---------- */
  var pop = document.getElementById('pop');
  if (pop && window.MMAKpopup) {
    var PKEY = 'mmak_popup';
    var start = Date.now();
    var getoond = false;
    var popTerug = null;
    var laatst = null;
    try { laatst = Number(localStorage.getItem(PKEY)) || null; } catch (e) {}

    var gelezen = function () {
      var h = document.documentElement.scrollHeight - window.innerHeight;
      return h > 0 ? Math.min(1, window.scrollY / h) : 1;
    };

    var sluitPop = function () {
      if (pop.hidden) return;
      pop.hidden = true;
      if (popTerug && popTerug.focus && document.contains(popTerug)) popTerug.focus();
      popTerug = null;
    };

    var toonPop = function () {
      getoond = true;
      try { localStorage.setItem(PKEY, String(Date.now())); } catch (e) {}
      popTerug = document.activeElement;
      pop.hidden = false;
      var eerste = pop.querySelector('.pop-x');
      if (eerste) eerste.focus();
    };

    var probeer = function () {
      if (!window.MMAKpopup.mag({
        toegestaan: true, keuzeGemaakt: !!keuze, getoond: getoond,
        laatst: laatst, nu: Date.now(), seconden: (Date.now() - start) / 1000, scroll: gelezen()
      })) return;
      toonPop();
      clearInterval(tikker);
    };

    var tikker = setInterval(probeer, 1000);
    window.addEventListener('scroll', function () { if (!getoond) probeer(); }, { passive: true });
    pop.addEventListener('click', function (e) {
      if (e.target.closest('[data-pop]')) sluitPop();
    });
    pop.addEventListener('keydown', function (e) { vangFocus(pop.querySelector('.pop-card'), e); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !pop.hidden) sluitPop();
    });
  }

  /* ---------- horizontal scroll rows ---------- */
  document.querySelectorAll('.app-in').forEach(function (app) {
    var phones = app.querySelectorAll('.phone');
    var buttons = [];
    app.querySelectorAll('.app-list li > span').forEach(function (label, i) {
      var button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-pressed', 'false');
      label.replaceWith(button);
      button.append(label);
      buttons.push(button);
      button.addEventListener('click', function () {
        buttons.forEach(function (item, index) {
          item.setAttribute('aria-pressed', String(i === index));
          phones[index].classList.toggle('selected', i === index);
        });
        phones[i].scrollIntoView({block:'nearest', inline:'center', behavior:reduce ? 'auto' : 'smooth'});
      });
    });
  });

  var gallery = document.querySelector('.showcase .row');
  if (gallery) {
    var grip = document.querySelector('.grip');
    var start, offset, dragged;
    gallery.addEventListener('pointerdown', function (e) {
      if (e.pointerType !== 'mouse' || e.button !== 0) return;
      start = e.clientX;
      offset = gallery.scrollLeft;
      dragged = false;
    });
    gallery.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse') return;
      grip.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px) translate(-50%,-50%) rotate(-12deg)';
      if (start == null || !(e.buttons & 1)) return;
      var delta = start - e.clientX;
      if (!dragged && Math.abs(delta) < 5) return;
      dragged = true;
      gallery.setPointerCapture(e.pointerId);
      gallery.classList.add('dragging');
      gallery.scrollLeft = offset + delta;
    });
    function release() {
      start = null;
      gallery.classList.remove('dragging');
    }
    gallery.addEventListener('lostpointercapture', release);
    gallery.addEventListener('pointerup', release);
    gallery.addEventListener('click', function (e) {
      if (dragged && e.detail && e.pointerType === 'mouse') e.preventDefault();
    });
  }

  document.querySelectorAll('[data-row]').forEach(function (wrapEl) {
    var row = wrapEl.querySelector('.row');
    var prev = wrapEl.querySelector('[data-prev]');
    var next = wrapEl.querySelector('[data-next]');
    if (!row || !prev || !next) return;
    var step = function () {
      var first = row.firstElementChild;
      return first ? first.getBoundingClientRect().width + parseFloat(getComputedStyle(row).columnGap) : row.clientWidth * 0.8;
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
  /* ---------- reviews: auto-sliding row on mobile (CSS makes it a scroll-snap row <=1020px) ---------- */
  document.querySelectorAll('.revs').forEach(function (row) {
    var cards = row.children, mq = window.matchMedia('(max-width:1020px)');
    var dots = document.createElement('div'); dots.className = 'rev-dots';
    [].forEach.call(cards, function (c, i) {
      var b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Review ' + (i + 1));
      b.addEventListener('click', function () { go(i); hold(); }); dots.appendChild(b);
    });
    row.after(dots);
    var cur = 0, timer = null, paused = false, inView = false;
    function go(i) { cur = (i + cards.length) % cards.length; row.scrollTo({ left: cards[cur].offsetLeft - row.firstElementChild.offsetLeft, behavior: 'smooth' }); }
    function mark() {
      var x = row.scrollLeft, best = 0;
      [].forEach.call(cards, function (c, i) { if (Math.abs(c.offsetLeft - cards[0].offsetLeft - x) < Math.abs(cards[best].offsetLeft - cards[0].offsetLeft - x)) best = i; });
      cur = best; [].forEach.call(dots.children, function (d, i) { d.setAttribute('aria-current', i === best ? 'true' : 'false'); });
    }
    function tick() { if (!paused && inView && mq.matches && !document.hidden) go(cur + 1); }
    function hold() { paused = true; clearTimeout(hold.t); hold.t = setTimeout(function () { paused = false; }, 8000); }
    row.addEventListener('scroll', function () { requestAnimationFrame(mark); }, { passive: true });
    row.addEventListener('touchstart', hold, { passive: true });
    row.addEventListener('pointerdown', hold);
    mark();
    if (reduce) return;
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { inView = es[0].isIntersecting; }, { threshold: .4 }).observe(row);
    timer = setInterval(tick, 5000);
  });
})();
