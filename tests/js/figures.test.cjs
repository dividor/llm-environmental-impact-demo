// The page's arithmetic and the way it writes numbers, on made-up figures small enough to check by hand.
const test = require('node:test');
const assert = require('node:assert/strict');
const demoFigures = require('../../web/figures.js');

// Two made-up countries: what a kWh of electricity costs in greenhouse gas (kg) and water (liters).
const zones = {
  AAA: {gwp_kg_per_kwh: 0.5, water_l_per_kwh: 2},
  BBB: {gwp_kg_per_kwh: 0.1, water_l_per_kwh: 4},
};
const figures = demoFigures(zones);

// Each step is [its value at zero tokens, its increase per token], in kWh, kg or liters.
const lowSteps = {
  energy_kwh: [0.001, 0.000002], gpus_kwh: [0.0004, 0.000001], server_kwh: [0.0002, 0.0000005],
  embodied_kg: [0.0001, 0], cooling_l: [0.002, 0.000001],
};
const highSteps = {
  energy_kwh: [0.002, 0.000004], gpus_kwh: [0.0008, 0.000002], server_kwh: [0.0004, 0.000001],
  embodied_kg: [0.0002, 0], cooling_l: [0.004, 0.000002],
};
const model = {stand_ins: [{default_zone: 'AAA', steps: {low: lowSteps, high: highSteps}}]};
// A second model to estimate from, which uses ten times as much.
const tenfold = steps => Object.fromEntries(Object.entries(steps).map(([name, line]) => [name, line.map(n => n * 10)]));
const bigger = {default_zone: 'BBB', steps: {low: tenfold(lowSteps), high: tenfold(highSteps)}};
const estimated = {stand_ins: [model.stand_ins[0], bigger]};

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-9, `${actual} is not ${expected}`);
}
function allClose(actual, expected) {
  assert.equal(actual.length, expected.length);
  actual.forEach((value, at) => close(value, expected[at]));
}

test('a step is read off its line at the number of tokens', () => {
  // 0.001 kWh at zero tokens, plus 0.000002 kWh for each of 500 tokens.
  close(figures.step(model, 0, 'low', 'energy_kwh', 500), 0.002);
  close(figures.step(model, 0, 'high', 'energy_kwh', 0), 0.002);
});

test('tokens spread over several requests pay the fixed part of a step once for each request', () => {
  // Three requests: 0.001 kWh at zero tokens for each, plus 0.000002 kWh for each of 500 tokens in all.
  close(figures.step(model, 0, 'low', 'energy_kwh', 500, 3), 0.004);
  // One request is what the page assumes when it is told nothing.
  close(figures.step(model, 0, 'low', 'energy_kwh', 500, 1), figures.step(model, 0, 'low', 'energy_kwh', 500));
});

test('several requests add up to the same as each one estimated alone', () => {
  for (const measure of ['energy', 'gwp', 'water']) {
    const together = figures.estimate(model, 'AAA', measure, 500, 3);
    const alone = [200, 200, 100].map(tokens => figures.estimate(model, 'AAA', measure, tokens));
    close(together.low, alone.reduce((sum, each) => sum + each.low, 0));
    close(together.high, alone.reduce((sum, each) => sum + each.high, 0));
  }
  // Low end: 4 Wh of energy, and 0.0003 kg of hardware + 0.004 kWh * 0.5 kg = 2.3 g.
  close(figures.estimate(model, 'AAA', 'energy', 500, 3).low, 4);
  close(figures.estimate(model, 'AAA', 'gwp', 500, 3).low, 2.3);
});

test('the parts of several requests still add up to their total', () => {
  const {total, low} = figures.split(model, 'AAA', 'energy', 500, 3);
  close(total.low, 4);
  // GPUs 0.0004 * 3 + 0.000001 * 500 = 1.7 Wh, servers 0.85 Wh, and what is left of 4 Wh.
  allClose(low, [1.7, 0.85, 1.45]);
});

test('energy is the same in every country, and is shown in Wh', () => {
  const home = figures.estimate(model, figures.DEFAULT_ZONE, 'energy', 500);
  const away = figures.estimate(model, 'BBB', 'energy', 500);
  close(home.low, 2);
  close(home.high, 4);
  close(away.low, 2);
  close(away.high, 4);
});

test('greenhouse gas is making the hardware plus the energy times the country\'s figure', () => {
  // Low end at home: 0.0001 kg of hardware + 0.002 kWh * 0.5 kg = 0.0011 kg = 1.1 g.
  const home = figures.estimate(model, figures.DEFAULT_ZONE, 'gwp', 500);
  close(home.low, 1.1);
  close(home.high, 2.2);
  // In the other country: 0.0001 + 0.002 * 0.1 = 0.0003 kg = 0.3 g.
  close(figures.estimate(model, 'BBB', 'gwp', 500).low, 0.3);
});

test('water is cooling plus the energy times the country\'s figure', () => {
  // Low end at home: (0.002 + 0.000001 * 500) liters of cooling + 0.002 kWh * 2 liters = 6.5 mL.
  close(figures.estimate(model, figures.DEFAULT_ZONE, 'water', 500).low, 6.5);
  // In the other country: 0.0025 + 0.002 * 4 = 10.5 mL.
  close(figures.estimate(model, 'BBB', 'water', 500).low, 10.5);
});

test('the default country is each stand-in\'s own', () => {
  // The bigger stand-in runs in BBB: 0.001 kg of hardware + 0.02 kWh * 0.1 kg = 3 g at its low end.
  close(figures.reading(estimated, 1, 'low', figures.DEFAULT_ZONE, 'gwp', 500), 0.003);
  close(figures.reading(estimated, 1, 'low', 'AAA', 'gwp', 500), 0.011);
});

test('a model estimated from several others spans their lowest and highest results', () => {
  const found = figures.estimate(estimated, 'AAA', 'energy', 500);
  close(found.low, 2);
  close(found.high, 40);
  assert.equal(found.lowAt, 0);
  assert.equal(found.highAt, 1);
});

test('energy splits into the GPUs, the rest of the servers, and cooling and power losses', () => {
  const {total, low, high} = figures.split(model, 'AAA', 'energy', 500);
  close(total.low, 2);
  // GPUs 0.9 Wh, servers 0.45 Wh, and what is left of 2 Wh.
  allClose(low, [0.9, 0.45, 0.65]);
  allClose(high, [1.8, 0.9, 1.3]);
  close(low[0] + low[1] + low[2], total.low);
});

test('a video\'s energy splits in two, because EcoLogits gives one figure for the server and its chips', () => {
  const video = {video: true, stand_ins: model.stand_ins};
  allClose(figures.split(video, 'AAA', 'energy', 0).low, [0.2, 0.8]);
});

test('greenhouse gas splits into making the electricity and making the hardware', () => {
  const {low, high} = figures.split(model, 'AAA', 'gwp', 500);
  allClose(low, [1, 0.1]);
  allClose(high, [2, 0.2]);
});

test('water splits into cooling the data center and the power stations', () => {
  allClose(figures.split(model, 'AAA', 'water', 500).low, [2.5, 4]);
});

test('each end of a split is taken from the stand-in that gave that end', () => {
  const {low, high} = figures.split(estimated, 'AAA', 'gwp', 500);
  // Lowest: the small model, 1 g of electricity and 0.1 g of hardware. Highest: the bigger one, tenfold.
  allClose(low, [1, 0.1]);
  allClose(high, [20, 2]);
});

test('a figure is written to two digits, with commas', () => {
  assert.equal(figures.figure(1234.5), '1,200');
  assert.equal(figures.figure(0.012345), '0.012');
  assert.equal(figures.figure(0.000001234), '0.0000012');
  assert.equal(figures.figure(1234.5, 3), '1,230');
  assert.equal(figures.figure(5), '5');
});

test('a whole number is rounded and written with commas', () => {
  assert.equal(figures.whole(1234.5), '1,235');
  assert.equal(figures.whole(0.4), '0');
});

test('a range is written once when both ends round to the same figure', () => {
  assert.equal(figures.span(1.2, 3.4), '1.2 to 3.4');
  assert.equal(figures.span(1.21, 1.22), '1.2');
  assert.equal(figures.span(1, 2, 2, '–'), '1–2');
});

test('an everyday comparison picks the unit its higher end fits', () => {
  const time = [[90, 1, 'seconds', 'second'], [5400, 60, 'minutes', 'minute'], [Infinity, 3600, 'hours', 'hour']];
  assert.equal(figures.compared(30, 45, time), '30 to 45 seconds');
  assert.equal(figures.compared(120, 180, time), '2 to 3 minutes');
  assert.equal(figures.compared(1, 1, time), '1 second');
  assert.equal(figures.compared(3600, 7200, time), '1 to 2 hours');
});

test('names are listed with commas and a final and', () => {
  assert.equal(figures.listed([]), '');
  assert.equal(figures.listed(['one']), 'one');
  assert.equal(figures.listed(['one', 'two']), 'one and two');
  assert.equal(figures.listed(['one', 'two', 'three']), 'one, two and three');
});

test('the gap between the chart\'s numbers is the next round number up', () => {
  assert.equal(figures.niceStep(0.3), 0.5);
  assert.equal(figures.niceStep(1), 1);
  assert.equal(figures.niceStep(2), 2);
  assert.equal(figures.niceStep(23), 25);
  assert.equal(figures.niceStep(70), 100);
});
