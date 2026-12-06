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

  return {DEFAULT_ZONE, figure, whole, span, compared, listed, niceStep, step, reading, estimate, split};
};
// Node's test runner loads this file as a module. A browser has no `module` and skips this line.
if (typeof module !== 'undefined') module.exports = demoFigures;
