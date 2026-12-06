// The page's arithmetic, and the way it writes numbers, kept apart from the rest of the page so
// that both can be tested without a browser. The build puts this file above the page's script.
// `demoFigures(zones)` takes each country's electricity figures, by EcoLogits' code, and gives
// back the functions that read EcoLogits' figures for a model.
const demoFigures = zones => {
  // Picked in the country list to mean the country where EcoLogits assumes the model runs.
  const DEFAULT_ZONE = 'default';
  const ENDS = ['low', 'high'];

  // ---- Numbers as text
  function figure(value, digits = 2) {
    return Number(value.toPrecision(digits)).toLocaleString('en-US', {maximumFractionDigits: 12});
  }
  function whole(value) {
    return Math.round(value).toLocaleString('en-US');
  }
  function span(low, high, digits, joiner = ' to ') {
    const from = figure(low, digits);
    const to = figure(high, digits);
    return from === to ? from : `${from}${joiner}${to}`;
  }
  // A range written in an everyday unit. `steps` lists [use below this amount, size of one, plural, singular].
  function compared(low, high, steps) {
    const [, size, plural, singular] = steps.find(([limit]) => high < limit);
    const text = span(low / size, high / size);
    return `${text} ${text === '1' ? singular : plural}`;
  }
  function listed(names) {
    return names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
  }
  // The gap between the numbers along the top of the chart: the next round number up from `raw`.
  function niceStep(raw) {
    const power = 10 ** Math.floor(Math.log10(raw));
    return [1, 2, 2.5, 5, 10].map(n => n * power).find(size => size >= raw);
  }

  // ---- Reading EcoLogits' figures
  // One step of the estimate for one of the models this one is estimated as. The build stored
  // each step as a straight line: its value at zero tokens and its increase per token.
  function step(model, at, end, name, tokens) {
    const [base, perToken] = model.stand_ins[at].steps[end][name];
    return base + perToken * tokens;
  }
  // One figure in kWh, kg or liters for one of the models this one is estimated as, at the low or
  // high end of EcoLogits' range. Greenhouse gas is the energy times the country's figure for each
  // kWh, plus making the hardware. Water is the energy times the country's figure, plus cooling.
  function reading(model, at, end, zone, measure, tokens) {
    const energy = step(model, at, end, 'energy_kwh', tokens);
    if (measure === 'energy') return energy;
    const grid = zones[zone === DEFAULT_ZONE ? model.stand_ins[at].default_zone : zone];
    if (measure === 'gwp') return step(model, at, end, 'embodied_kg', tokens) + energy * grid.gwp_kg_per_kwh;
    return step(model, at, end, 'cooling_l', tokens) + energy * grid.water_l_per_kwh;
  }
  // The lowest and highest estimate across the models this one is estimated as, in Wh, grams or mL.
  function estimate(model, zone, measure, tokens) {
    const found = {low: Infinity, high: -Infinity, lowAt: 0, highAt: 0};
    model.stand_ins.forEach((standIn, at) => {
      const low = reading(model, at, 'low', zone, measure, tokens) * 1000;
      const high = reading(model, at, 'high', zone, measure, tokens) * 1000;
      if (low < found.low) Object.assign(found, {low, lowAt: at});
      if (high > found.high) Object.assign(found, {high, highAt: at});
    });
    return found;
  }
  // Each total split into its parts, for the lowest and the highest estimate.
  function split(model, zone, measure, tokens) {
    const total = estimate(model, zone, measure, tokens);
    const ends = [[total.lowAt, total.low], [total.highAt, total.high]].map(([at, sum], which) => {
      const part = name => step(model, at, ENDS[which], name, tokens) * 1000;
      if (measure === 'energy') {
        const server = part('server_kwh');
        if (model.video) return [server, sum - server];
        const gpus = part('gpus_kwh');
        return [gpus, server, sum - gpus - server];
      }
      if (measure === 'gwp') {
        const hardware = part('embodied_kg');
        return [sum - hardware, hardware];
      }
      const cooling = part('cooling_l');
      return [cooling, sum - cooling];
    });
    return {total, low: ends[0], high: ends[1]};
  }

  // ---- Everyday comparisons
  // Other ways to write a figure than in Wh, grams and mL. Each list of units is
  // [use below this amount, size of one, plural, singular].
  const TIME_STEPS = [[90, 1, 'seconds', 'second'], [5400, 60, 'minutes', 'minute'], [172800, 3600, 'hours', 'hour'],
    [63072000, 86400, 'days', 'day'], [Infinity, 31536000, 'years', 'year']];
  const ROAD_STEPS = [[1, 0.01, 'centimeters', 'centimeter'], [1000, 1, 'meters', 'meter'], [Infinity, 1000, 'kilometers', 'kilometer']];
  const WATER_STEPS = [[10, 0.05, 'drops', 'drop'], [500, 5, 'teaspoons', 'teaspoon'], [25000, 250, 'glasses', 'glass'],
    [Infinity, 10000, 'buckets', 'bucket']];
  // The US EPA's average gasoline car emits about 400 grams of CO2 a mile.
  const GRAMS_PER_METER = 400 / 1609.344;
  // One cow belches about 220 pounds of methane a year, and methane warms the air 28 times as much as
  // CO2 (UC Davis, 2019). Another 1 to 3 percent of a cow's methane leaves from its other end (Dressler
  // et al., Translational Animal Science, 2024), counted here as 2 percent. In all a cow gives off
  // about 224 pounds a year, 2,851 kg of CO2e, so one gram takes a cow about 11 seconds.
  const COW_OTHER_END_SHARE = 0.02;
  const COW_SECONDS_PER_GRAM = 365 * 86400 / (220 / (1 - COW_OTHER_END_SHARE) * 453.59237 * 28);
  // An adult dog needs about one ounce of water a day for each pound it weighs, and a golden retriever
  // weighs 55 to 75 pounds (American Kennel Club). A 65-pound dog needs 65 US fluid ounces a day,
  // 1.92 liters. So water is counted in golden retrievers: how many would drink that much in a day.
  const DOGS_PER_ML = 1 / (65 * 29.5735295625);
  const DOG_STEPS = [[Infinity, 1, 'golden retrievers', 'golden retriever']];
  // For each set of units the page offers and each measure: what one Wh, gram or mL comes to (`per`),
  // and the units to count that in. The page's script holds the banner and the sentence for each.
  const EVERYDAY = {
    real: {
      // A 100-watt bulb runs for 36 seconds on 1 Wh.
      energy: {per: 36, steps: TIME_STEPS},
      gwp: {per: 1 / GRAMS_PER_METER, steps: ROAD_STEPS},
      water: {per: 1, steps: WATER_STEPS},
    },
    comedy: {
      // A human brain runs on about 20 watts (Balasubramanian, PNAS, 2021): 180 seconds on 1 Wh.
      energy: {per: 180, steps: TIME_STEPS},
      gwp: {per: COW_SECONDS_PER_GRAM, steps: TIME_STEPS},
      water: {per: DOGS_PER_ML, steps: DOG_STEPS},
    },
  };
  // The unit a column of figures is written in, picked from one amount of Wh, grams or mL:
  // [how many Wh, grams or mL make one of it, its name, its name for one].
  function everydayUnit(units, measure, value) {
    const {per, steps} = EVERYDAY[units][measure];
    const [, size, plural, singular] = steps.find(([limit]) => value * per < limit);
    return [size / per, plural, singular];
  }
  // A range of Wh, grams or mL written in everyday units, as "2 to 3 minutes".
  function everyday(units, measure, low, high) {
    const {per, steps} = EVERYDAY[units][measure];
    return compared(low * per, high * per, steps);
  }

  return {
    DEFAULT_ZONE, TIME_STEPS, figure, whole, span, compared, listed, niceStep, step, reading, estimate, split,
    everydayUnit, everyday,
  };
};
// Node's test runner loads this file as a module. A browser has no `module` and skips this line.
if (typeof module !== 'undefined') module.exports = demoFigures;
