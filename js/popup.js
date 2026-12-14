/**
 * MMAK Coaching - wanneer mag de aanmeldpopup verschijnen?
 * Zuivere regel: dezelfde code draait in de browser (window.MMAKpopup) en in de test (require).
 * Pas na de cookiekeuze, daarna na 45 seconden of 60 procent scrollen, hooguit eens per 30 dagen.
 */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.MMAKpopup = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var REGELS = {
    seconden: 45,   // zo lang op de pagina
    scroll: 0.6,    // of zo ver doorgelezen
    dagen: 30       // en daarna een maand niet meer
  };

  var DAG = 86400000;

  /**
   * @param {{toegestaan:boolean, keuzeGemaakt:boolean, getoond:boolean,
   *          laatst:?number, nu:number, seconden:number, scroll:number}} staat
   * @returns {boolean}
   */
  function mag(staat) {
    var s = staat || {};
    if (!s.toegestaan) return false;          // deze pagina toont geen popup
    if (!s.keuzeGemaakt) return false;        // eerst de cookiekeuze
    if (s.getoond) return false;              // in dit bezoek al geweest
    if (typeof s.laatst === 'number' && isFinite(s.laatst)) {
      if (!(s.nu - s.laatst >= REGELS.dagen * DAG)) return false;
    }
    return s.seconden >= REGELS.seconden || s.scroll >= REGELS.scroll;
  }

  return { mag: mag, REGELS: REGELS, DAG: DAG };
});
