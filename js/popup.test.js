/** node --test "js/*.test.js" */
const test = require('node:test');
const assert = require('node:assert');
const { mag, REGELS, DAG } = require('./popup.js');

const NU = Date.UTC(2026, 11, 14, 12, 0, 0);
const basis = { toegestaan: true, keuzeGemaakt: true, getoond: false, laatst: null, nu: NU, seconden: 0, scroll: 0 };

test('zonder reden blijft de popup weg', () => {
  assert.strictEqual(mag(basis), false);
  assert.strictEqual(mag(), false);
  assert.strictEqual(mag({}), false);
});

test('na 45 seconden mag hij, daarvoor niet', () => {
  assert.strictEqual(mag({ ...basis, seconden: 44.9 }), false);
  assert.strictEqual(mag({ ...basis, seconden: 45 }), true);
  assert.strictEqual(REGELS.seconden, 45);
});

test('of na 60 procent scrollen', () => {
  assert.strictEqual(mag({ ...basis, scroll: 0.59 }), false);
  assert.strictEqual(mag({ ...basis, scroll: 0.6 }), true);
  assert.strictEqual(REGELS.scroll, 0.6);
});

test('niet voordat de cookiekeuze is gemaakt', () => {
  assert.strictEqual(mag({ ...basis, keuzeGemaakt: false, seconden: 120, scroll: 1 }), false);
});

test('niet op een pagina die hem niet toestaat', () => {
  assert.strictEqual(mag({ ...basis, toegestaan: false, seconden: 120, scroll: 1 }), false);
});

test('hooguit eens per 30 dagen', () => {
  const net = { ...basis, seconden: 120, laatst: NU - 29 * DAG };
  const lang = { ...basis, seconden: 120, laatst: NU - 30 * DAG };
  assert.strictEqual(mag(net), false);
  assert.strictEqual(mag(lang), true);
  assert.strictEqual(REGELS.dagen, 30);
});

test('in hetzelfde bezoek maar een keer', () => {
  assert.strictEqual(mag({ ...basis, seconden: 120, getoond: true }), false);
});

test('rare opslagwaarden blokkeren de popup niet', () => {
  assert.strictEqual(mag({ ...basis, seconden: 120, laatst: NaN }), true);
  assert.strictEqual(mag({ ...basis, seconden: 120, laatst: null }), true);
  assert.strictEqual(mag({ ...basis, seconden: 120, laatst: 'gisteren' }), true);
});

test('de regel is zuiver: de staat blijft ongewijzigd', () => {
  const staat = { ...basis, seconden: 60 };
  const kopie = { ...staat };
  mag(staat);
  assert.deepStrictEqual(staat, kopie);
});
