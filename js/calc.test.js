/** node --test js/ */
const test = require('node:test');
const assert = require('node:assert');
const { bereken, ACTIVITEIT, DOEL, EIWIT } = require('./calc.js');

const man = { geslacht: 'man', leeftijd: 30, lengte: 180, gewicht: 80, activiteit: 'matig', doel: 'onderhouden' };
const vrouw = { geslacht: 'vrouw', leeftijd: 30, lengte: 165, gewicht: 60, activiteit: 'zittend', doel: 'onderhouden' };

test('Mifflin-St Jeor voor een man', () => {
  // 10*80 + 6.25*180 - 5*30 + 5 = 1780
  assert.strictEqual(bereken(man).bmr, 1780);
});

test('Mifflin-St Jeor voor een vrouw', () => {
  // 10*60 + 6.25*165 - 5*30 - 161 = 1320,25
  assert.strictEqual(bereken(vrouw).bmr, 1320);
});

test('onderhoud is bmr maal de activiteitsfactor', () => {
  const r = bereken(man);
  assert.strictEqual(r.activiteitFactor, 1.55);
  assert.strictEqual(r.onderhoud, 2760); // 1780 * 1,55 = 2759 -> op tientallen
  assert.strictEqual(r.kcal, r.onderhoud);
});

test('afvallen is 20 procent eraf, aankomen 10 procent erbij', () => {
  const onderhoud = bereken(man).onderhoud;
  const min = bereken({ ...man, doel: 'afvallen' });
  const plus = bereken({ ...man, doel: 'aankomen' });
  assert.strictEqual(min.kcal, 2210); // 1780 * 1,55 * 0,8 = 2207,2 -> op tientallen
  assert.strictEqual(plus.kcal, 3030); // 1780 * 1,55 * 1,1 = 3034,9 -> op tientallen
  assert.ok(min.kcal < onderhoud && plus.kcal > onderhoud);
  assert.strictEqual(min.doelLabel, 'Afvallen');
});

test('eiwit is 1,6 tot 2,2 gram per kilo', () => {
  const r = bereken(man);
  assert.deepStrictEqual([r.eiwitMin, r.eiwitMax], [128, 176]);
  assert.deepStrictEqual(EIWIT, [1.6, 2.2]);
  assert.ok(r.eiwitMin < r.eiwitMax);
});

test('elke activiteitstrap geeft meer calorieen dan de vorige', () => {
  const waarden = ACTIVITEIT.map(([sleutel]) => bereken({ ...man, activiteit: sleutel }).kcal);
  for (let i = 1; i < waarden.length; i++) assert.ok(waarden[i] > waarden[i - 1], ACTIVITEIT[i][0]);
  assert.strictEqual(ACTIVITEIT.length, 5);
  assert.strictEqual(DOEL.length, 3);
});

test('komma of punt in de invoer maakt niet uit', () => {
  assert.strictEqual(bereken({ ...man, gewicht: '80,5' }).bmr, bereken({ ...man, gewicht: '80.5' }).bmr);
  assert.strictEqual(bereken({ ...man, gewicht: '80' }).bmr, 1780);
});

test('onmogelijke of ontbrekende invoer geeft null', () => {
  assert.strictEqual(bereken(), null);
  assert.strictEqual(bereken({}), null);
  assert.strictEqual(bereken({ ...man, geslacht: 'onbekend' }), null);
  assert.strictEqual(bereken({ ...man, gewicht: '' }), null);
  assert.strictEqual(bereken({ ...man, gewicht: 0 }), null);
  assert.strictEqual(bereken({ ...man, gewicht: 999 }), null);
  assert.strictEqual(bereken({ ...man, leeftijd: 3 }), null);
  assert.strictEqual(bereken({ ...man, lengte: 50 }), null);
  assert.strictEqual(bereken({ ...man, activiteit: 'soms' }), null);
  assert.strictEqual(bereken({ ...man, doel: 'droog' }), null);
});

test('de uitkomst is zuiver: dezelfde invoer geeft dezelfde uitkomst', () => {
  const invoer = { ...man };
  const eerste = bereken(invoer);
  const tweede = bereken(invoer);
  assert.deepStrictEqual(eerste, tweede);
  assert.deepStrictEqual(invoer, man); // de invoer wordt niet aangepast
});
