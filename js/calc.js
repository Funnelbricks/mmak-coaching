/**
 * MMAK Coaching - calorie- en eiwitrichtlijn.
 * Zuivere rekenfunctie: dezelfde code draait in de browser (window.MMAKcalc) en in de test (require).
 * Mifflin-St Jeor voor de ruststofwisseling, maal een activiteitsfactor, daarna de doelcorrectie.
 */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.MMAKcalc = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var ACTIVITEIT = [
    ['zittend', 1.2, 'Weinig beweging, zittend werk'],
    ['licht', 1.375, '1 tot 2 keer per week sporten'],
    ['matig', 1.55, '3 tot 4 keer per week sporten'],
    ['actief', 1.725, '5 tot 6 keer per week sporten'],
    ['zeer-actief', 1.9, 'Elke dag sporten of zwaar werk']
  ];

  var DOEL = [
    ['afvallen', 0.8, 'Afvallen'],
    ['onderhouden', 1, 'Op gewicht blijven'],
    ['aankomen', 1.1, 'Aankomen']
  ];

  var GRENS = { leeftijd: [14, 90], lengte: [120, 230], gewicht: [35, 250] };
  var EIWIT = [1.6, 2.2]; // gram per kilo lichaamsgewicht

  function zoek(lijst, sleutel) {
    for (var i = 0; i < lijst.length; i++) if (lijst[i][0] === sleutel) return lijst[i];
    return null;
  }

  function getal(waarde, grens) {
    var n = typeof waarde === 'number' ? waarde : parseFloat(String(waarde).replace(',', '.'));
    if (!isFinite(n) || n < grens[0] || n > grens[1]) return null;
    return n;
  }

  function afronden(n, stap) {
    return Math.round(n / stap) * stap;
  }

  /**
   * @param {{geslacht:string, leeftijd:number, lengte:number, gewicht:number, activiteit:string, doel:string}} invoer
   * @returns {object|null} null bij ontbrekende of onmogelijke invoer.
   */
  function bereken(invoer) {
    var i = invoer || {};
    if (i.geslacht !== 'man' && i.geslacht !== 'vrouw') return null;
    var leeftijd = getal(i.leeftijd, GRENS.leeftijd);
    var lengte = getal(i.lengte, GRENS.lengte);
    var gewicht = getal(i.gewicht, GRENS.gewicht);
    var act = zoek(ACTIVITEIT, i.activiteit);
    var doel = zoek(DOEL, i.doel);
    if (leeftijd === null || lengte === null || gewicht === null || !act || !doel) return null;

    var bmr = 10 * gewicht + 6.25 * lengte - 5 * leeftijd + (i.geslacht === 'man' ? 5 : -161);
    var onderhoud = bmr * act[1];
    var kcal = onderhoud * doel[1];

    return {
      bmr: Math.round(bmr),
      onderhoud: afronden(onderhoud, 10),
      kcal: afronden(kcal, 10),
      eiwitMin: Math.round(gewicht * EIWIT[0]),
      eiwitMax: Math.round(gewicht * EIWIT[1]),
      activiteitFactor: act[1],
      doelFactor: doel[1],
      doelLabel: doel[2]
    };
  }

  return { bereken: bereken, ACTIVITEIT: ACTIVITEIT, DOEL: DOEL, GRENS: GRENS, EIWIT: EIWIT };
});
