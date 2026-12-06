// The everyday units the page can write a figure in (light-bulb time, car distance, drops to buckets,
// brain power, cow gas and golden retrievers), on amounts small enough to work out by hand.
const test = require('node:test');
const assert = require('node:assert/strict');
const demoFigures = require('../../web/figures.js');

// These functions read no country's electricity figures.
const figures = demoFigures({});

// A 65-pound golden retriever drinks 65 US fluid ounces a day, and a fluid ounce is 29.5735295625 mL.
const ML_PER_DOG = 65 * 29.5735295625;

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-9 * Math.abs(expected), `${actual} is not ${expected}`);
}

test('water in Comedy units is a number of golden retrievers', () => {
  assert.equal(figures.everyday('comedy', 'water', ML_PER_DOG, ML_PER_DOG), '1 golden retriever');
  assert.equal(figures.everyday('comedy', 'water', ML_PER_DOG / 2, ML_PER_DOG * 2), '0.5 to 2 golden retrievers');
  // 1 mL is 1 / 1922.28 of a dog's day.
  assert.equal(figures.everyday('comedy', 'water', 1, 1), '0.00052 golden retrievers');
});

test('golden retrievers are counted however much water there is, never turned into another unit', () => {
  assert.equal(figures.everyday('comedy', 'water', ML_PER_DOG * 1e6, ML_PER_DOG * 1e6), '1,000,000 golden retrievers');
  for (const amount of [0.001, 5, 5e9]) {
    const [size, plural, singular] = figures.everydayUnit('comedy', 'water', amount);
    close(size, ML_PER_DOG);
    assert.deepEqual([plural, singular], ['golden retrievers', 'golden retriever']);
  }
});

test('greenhouse gas in Comedy units is how long one cow takes to give off that much', () => {
  // A cow belches 220 pounds of methane a year, which is 98 percent of its methane: 224.49 pounds in
  // all, 101,826.86 grams. Over 100 years methane counts 25.3 times: 2,576,219 grams of CO2e in
  // 31,536,000 seconds, so 12.24 seconds for each gram.
  assert.equal(figures.everyday('comedy', 'gwp', 1, 1), '12 seconds');
  assert.equal(figures.everyday('comedy', 'gwp', 7, 7), '86 seconds');
  // 8 grams take 97.9 seconds, which is past 90 seconds, so it is written in minutes.
  assert.equal(figures.everyday('comedy', 'gwp', 8, 8), '1.6 minutes');
  // The higher end picks the unit for both ends.
  assert.equal(figures.everyday('comedy', 'gwp', 1, 8), '0.2 to 1.6 minutes');
});

test('energy in Comedy units is how long a 20-watt brain runs', () => {
  // 1 Wh runs 20 watts for a twentieth of an hour, 180 seconds.
  assert.equal(figures.everyday('comedy', 'energy', 0.25, 0.25), '45 seconds');
  assert.equal(figures.everyday('comedy', 'energy', 1, 1), '3 minutes');
  assert.equal(figures.everyday('comedy', 'energy', 30, 30), '1.5 hours');
});

test('energy in Real world units is how long a 100-watt bulb stays lit', () => {
  // 1 Wh runs 100 watts for a hundredth of an hour, 36 seconds.
  assert.equal(figures.everyday('real', 'energy', 1 / 36, 1 / 36), '1 second');
  assert.equal(figures.everyday('real', 'energy', 1, 1), '36 seconds');
  assert.equal(figures.everyday('real', 'energy', 2.5, 2.5), '1.5 minutes');
});

test('greenhouse gas in Real world units is how far a gasoline car drives', () => {
  // 400 grams a mile, and a mile is 1,609.344 meters: 4.02 meters for each gram.
  assert.equal(figures.everyday('real', 'gwp', 0.1, 0.1), '40 centimeters');
  assert.equal(figures.everyday('real', 'gwp', 1, 1), '4 meters');
  assert.equal(figures.everyday('real', 'gwp', 400, 400), '1.6 kilometers');
});

test('water in Real world units runs from drops to buckets', () => {
  assert.equal(figures.everyday('real', 'water', 0.05, 0.05), '1 drop');
  assert.equal(figures.everyday('real', 'water', 1, 1), '20 drops');
  assert.equal(figures.everyday('real', 'water', 250, 250), '50 teaspoons');
  assert.equal(figures.everyday('real', 'water', 500, 500), '2 glasses');
  assert.equal(figures.everyday('real', 'water', 25000, 25000), '2.5 buckets');
});

test('the unit of a column is picked from one amount, and says how much makes one of it', () => {
  // 1 Wh lights the bulb for 36 seconds, so a second of light is a 36th of a Wh.
  const [second, seconds, oneSecond] = figures.everydayUnit('real', 'energy', 1);
  close(second, 1 / 36);
  assert.deepEqual([seconds, oneSecond], ['seconds', 'second']);
  // 100 Wh lights it for 3,600 seconds, which is written in minutes: a minute of light is 60 / 36 Wh.
  const [minute, minutes] = figures.everydayUnit('real', 'energy', 100);
  close(minute, 60 / 36);
  assert.equal(minutes, 'minutes');
  const [drop, drops] = figures.everydayUnit('real', 'water', 1);
  close(drop, 0.05);
  assert.equal(drops, 'drops');
});

test('each set of units covers energy, greenhouse gas and water, and no other set is answered', () => {
  for (const units of ['real', 'comedy']) {
    for (const measure of ['energy', 'gwp', 'water']) {
      assert.match(figures.everyday(units, measure, 1, 2), /^[\d.,]+ to [\d.,]+ \D+$/);
    }
  }
  assert.throws(() => figures.everyday('scientific', 'water', 1, 2), TypeError);
  assert.throws(() => figures.everydayUnit('scientific', 'water', 1), TypeError);
});
